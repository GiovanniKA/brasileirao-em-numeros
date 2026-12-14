"""Como o modelo foi na temporada inteira, jogo a jogo, contra o mercado e contra um chute ingênuo.

- Modelo: Elo v2 de antes de cada jogo (tabela elo2, sem olhar o futuro) e a camada de placar de hoje.
- Mercado: odds médias de fechamento (tabela odds), sem a margem das casas.
- Combinado: média do modelo com o mercado.
- Ingênuo: a frequência de vitória do mandante, empate e vitória do visitante nas cinco temporadas anteriores.
Medidas: perda logarítmica (menor é melhor; chutar 1/3 em tudo dá 1,099), Brier (menor é melhor) e quantas vezes o
resultado mais provável aconteceu.

    .venv/bin/python scripts/avaliacao_temporada.py [temporada]  ->  relatorios/avaliacao_2026.md, painel/avaliacao.csv
"""
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from elo import matriz_placar  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main(temporada=2026):
    con = sqlite3.connect(ROOT / "data" / "brasileirao.db")
    p = json.loads((ROOT / "data" / "processed" / "modelo2.json").read_text())["placar"]
    j = pd.read_sql(f"""SELECT p.partida_id, p.rodada, p.mandante, p.visitante, p.gols_mandante gm, p.gols_visitante gv,
                               e.elo_mandante, e.elo_visitante, e.mando, o.AvgCH, o.AvgCD, o.AvgCA
                        FROM partidas p JOIN elo2 e ON e.temporada = p.temporada AND e.mandante = p.mandante AND e.visitante = p.visitante
                             AND e.competicao = 'Série A'
                        LEFT JOIN odds o ON o.partida_id = p.partida_id
                        WHERE p.temporada = {temporada} AND p.gols_mandante IS NOT NULL""", con).drop_duplicates("partida_id")
    res = np.where(j.gm > j.gv, 0, np.where(j.gm == j.gv, 1, 2))
    x = ((j.elo_mandante + j.mando - j.elo_visitante) / 400).to_numpy()
    P = matriz_placar(np.exp(p["a_m"] + p["b_m"] * x), np.exp(p["a_v"] + p["b_v"] * x), p["theta"])
    mod = np.stack([np.tril(P, -1).sum((1, 2)), np.trace(P, axis1=1, axis2=2), np.triu(P, 1).sum((1, 2))], 1)
    inv = 1 / j[["AvgCH", "AvgCD", "AvgCA"]].to_numpy(float)
    mkt = inv / inv.sum(1, keepdims=True)
    h = pd.read_sql(f"SELECT gols_mandante gm, gols_visitante gv FROM partidas WHERE temporada BETWEEN {temporada - 5} AND {temporada - 1} AND gols_mandante IS NOT NULL", con)
    base = np.array([(h.gm > h.gv).mean(), (h.gm == h.gv).mean(), (h.gm < h.gv).mean()])
    ing = np.tile(base, (len(j), 1))
    com = np.where(np.isnan(mkt), mod, (mod + np.nan_to_num(mkt)) / 2)
    tem = ~np.isnan(mkt).any(1)
    Y = np.eye(3)[res]
    def medir(Q, m):
        q = Q[m]; y = Y[m]; r = res[m]
        return {"jogos": int(m.sum()), "perda_log": float(-np.log(q[np.arange(len(q)), r]).mean()),
                "brier": float(((q - y) ** 2).sum(1).mean()), "acerto_favorito": float((q.argmax(1) == r).mean())}
    linhas = []
    for nome, Q in (("Modelo", mod), ("Mercado", mkt), ("Combinado", com), ("Ingênuo", ing)):
        linhas.append({"versao": nome, "recorte": "jogos com odds", **medir(Q, tem)})
    linhas.append({"versao": "Modelo", "recorte": "todos os jogos", **medir(mod, np.ones(len(j), bool))})
    # por turno, para ver se o modelo piorou ou melhorou ao longo do ano
    for nome, Q in (("Modelo", mod), ("Mercado", mkt)):
        for turno, m in (("1º turno", tem & (j.rodada <= 19).to_numpy()), ("2º turno", tem & (j.rodada > 19).to_numpy())):
            linhas.append({"versao": nome, "recorte": turno, **medir(Q, m)})
    # calibração: quando o modelo diz X% de vitória do mandante, quanto acontece
    faixas = pd.cut(mod[:, 0], [0, .2, .35, .5, .65, 1])
    cal = pd.DataFrame({"faixa": faixas, "prev": mod[:, 0], "real": res == 0}).groupby("faixa", observed=True).agg(jogos=("real", "size"), previsto=("prev", "mean"), aconteceu=("real", "mean"))
    t = pd.DataFrame(linhas)
    t.round(4).to_csv(ROOT / "data" / "processed" / "painel" / "avaliacao.csv", index=False)
    with open(ROOT / "relatorios" / f"avaliacao_{temporada}.md", "w") as f:
        f.write(f"# Como o modelo foi em {temporada}\n\nGerado por scripts/avaliacao_temporada.py. Perda logarítmica e Brier: menor é melhor; "
                "chutar 1/3 em tudo dá perda de 1,099.\n\n")
        f.write(t.round(3).to_markdown(index=False) + "\n\n## Calibração do modelo (vitória do mandante)\n\n")
        f.write(cal.round(3).to_markdown() + "\n")
    print(t.round(3).to_string(index=False)); print(cal.round(3).to_string())
    return t, cal


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2026)
