"""Time já rebaixado rende menos? Compara o resultado real com o que o Elo esperava.

Para cada jogo da Série A (2006 em diante, 20 clubes e 4 rebaixados), vê pela tabela antes do jogo se cada clube já
estava matematicamente rebaixado: nem vencendo tudo o que falta ele alcança 17 clubes que já têm mais pontos.
Medida: resultado (1 vitória, 0,5 empate, 0 derrota) menos a expectativa do Elo v2 antes do jogo, com o mando.
Grupo de controle: clubes da zona (17º a 20º) ainda vivos, nas mesmas 6 últimas rodadas.

    .venv/bin/python scripts/rebaixado.py
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def jogos(con):
    p = pd.read_sql("""SELECT temporada, data, mandante, visitante, gols_mandante gm, gols_visitante gv FROM partidas
                       WHERE gols_mandante IS NOT NULL AND temporada BETWEEN 2006 AND 2026 ORDER BY data""", con)
    e = pd.read_sql("SELECT temporada, mandante, visitante, elo_mandante, elo_visitante, mando FROM elo2 WHERE competicao = 'Série A'", con)
    p["dia"] = p.data.str[:10]
    # num turno e returno cada mandante x visitante acontece uma vez por ano; as datas das fontes às vezes diferem
    return p.merge(e.drop_duplicates(["temporada", "mandante", "visitante"]), on=["temporada", "mandante", "visitante"], how="left")


def marcar(p):
    """Para cada jogo: situação de cada lado antes do jogo (rebaixado, zona ou outro) e rodadas que faltavam."""
    linhas = []
    for ano, g in p.groupby("temporada"):
        clubes = sorted(set(g.mandante) | set(g.visitante))
        if len(clubes) != 20:
            continue
        pts = dict.fromkeys(clubes, 0); jg = dict.fromkeys(clubes, 0)
        for dia, d in g.groupby("dia", sort=True):
            # situação antes dos jogos do dia
            ordem = sorted(clubes, key=lambda c: -pts[c])
            sit = {}
            for c in clubes:
                maxp = pts[c] + 3 * (38 - jg[c])
                acima = sum(pts[o] > maxp for o in clubes if o != c)
                sit[c] = "rebaixado" if acima >= 17 else ("zona" if ordem.index(c) >= 16 else "outro")
            for r in d.itertuples():
                if pd.isna(r.elo_mandante):
                    continue
                x = (r.elo_mandante + r.mando - r.elo_visitante) / 400
                e = 1 / (1 + 10 ** -x)
                s = 1.0 if r.gm > r.gv else 0.5 if r.gm == r.gv else 0.0
                for lado, c, o, esp, res in (("casa", r.mandante, r.visitante, e, s), ("fora", r.visitante, r.mandante, 1 - e, 1 - s)):
                    linhas.append({"temporada": ano, "dia": dia, "clube": c, "lado": lado, "situacao": sit[c], "sit_adv": sit[o], "falta": 38 - jg[c],
                                   "esperado": esp, "real": res, "pontos": 3 if res == 1 else 1 if res == 0.5 else 0})
            for r in d.itertuples():
                jg[r.mandante] += 1; jg[r.visitante] += 1
                pts[r.mandante] += 3 if r.gm > r.gv else 1 if r.gm == r.gv else 0
                pts[r.visitante] += 3 if r.gv > r.gm else 1 if r.gm == r.gv else 0
    return pd.DataFrame(linhas)


def resumo(x, rng):
    d = (x.real - x.esperado).to_numpy()
    b = [rng.choice(d, len(d)).mean() for _ in range(4000)]
    return pd.Series({"jogos": len(d), "esperado": x.esperado.mean(), "real": x.real.mean(), "diferenca": d.mean(),
                      "ic_baixo": np.percentile(b, 5), "ic_alto": np.percentile(b, 95), "pontos_por_jogo": x.pontos.mean()})


def main():
    con = sqlite3.connect(ROOT / "data" / "brasileirao.db")
    m = marcar(jogos(con))
    rng = np.random.default_rng(1)
    fim = m[(m.falta <= 6) & (m.temporada < 2026)]
    tab = []
    for nome, x in [("Já rebaixado (todos)", fim[fim.situacao == "rebaixado"]),
                    ("Já rebaixado, em casa", fim[(fim.situacao == "rebaixado") & (fim.lado == "casa")]),
                    ("Já rebaixado, fora", fim[(fim.situacao == "rebaixado") & (fim.lado == "fora")]),
                    ("Na zona, ainda vivo", fim[fim.situacao == "zona"]),
                    ("Rival de quem já caiu", None)]:
        if x is None:  # o outro lado dos jogos de quem já caiu
            x = fim[(fim.sit_adv == "rebaixado") & (fim.situacao != "rebaixado")]
        tab.append(resumo(x, rng).rename(nome))
    t = pd.DataFrame(tab)
    print(t.round(3).to_string())
    print(fim[fim.situacao == "rebaixado"].groupby("temporada").size().to_dict())
    print("\ntemporadas com time já rebaixado nas 6 últimas rodadas:", fim[fim.situacao == "rebaixado"].temporada.nunique())
    return t


if __name__ == "__main__":
    main()


def probs(x, p):
    """Vitória, empate e derrota do mandante pela camada de placar do Elo v2 (x já com o mando)."""
    from elo import matriz_placar
    P = matriz_placar(np.exp(p["a_m"] + p["b_m"] * x), np.exp(p["a_v"] + p["b_v"] * x), p["theta"])
    return np.stack([np.tril(P, -1).sum((1, 2)), np.trace(P, axis1=1, axis2=2), np.triu(P, 1).sum((1, 2))], 1)


def penalidade(con, m=None):
    """Pontos de Elo a tirar de quem já caiu: o valor que melhor prevê esses jogos, e o teste fora da amostra.

    Fora da amostra: para cada temporada, a penalidade é ajustada só com as outras e usada nela.
    """
    import json
    p = json.loads((ROOT / "data" / "processed" / "modelo2.json").read_text())["placar"]
    g = jogos(con)
    m = marcar(g) if m is None else m
    casa = m[m.lado == "casa"].reset_index(drop=True)
    j = casa[((casa.situacao == "rebaixado") | (casa.sit_adv == "rebaixado")) & (casa.temporada < 2026)].copy()
    j = j.merge(g[["temporada", "dia", "mandante", "elo_mandante", "elo_visitante", "mando", "gm", "gv"]].rename(columns={"mandante": "clube"}),
                on=["temporada", "dia", "clube"])
    base = (j.elo_mandante + j.mando - j.elo_visitante).to_numpy()
    sinal = np.where(j.situacao == "rebaixado", -1.0, 0) + np.where(j.sit_adv == "rebaixado", 1.0, 0)  # quem caiu perde força
    y = np.where(j.gm > j.gv, 0, np.where(j.gm == j.gv, 1, 2))
    ll = lambda P, idx: -np.log(probs((base[idx] + sinal[idx] * P) / 400, p)[np.arange(idx.sum()), y[idx]]).mean()
    grade = np.arange(0, 301, 10)
    tudo = np.ones(len(j), bool)
    melhor = min(grade, key=lambda P: ll(P, tudo))
    fora = []
    for t in sorted(j.temporada.unique()):
        tr, te = (j.temporada != t).to_numpy(), (j.temporada == t).to_numpy()
        Pt = min(grade, key=lambda P: ll(P, tr))
        fora.append((te.sum(), ll(Pt, te), ll(0, te), Pt))
    n = sum(f[0] for f in fora)
    return {"jogos": len(j), "penalidade": int(melhor), "logloss_sem": ll(0, tudo), "logloss_com": ll(melhor, tudo),
            "fora_sem": sum(f[0] * f[2] for f in fora) / n, "fora_com": sum(f[0] * f[1] for f in fora) / n,
            "penalidade_por_ano": [f[3] for f in fora]}


PENALIDADE = 160  # pontos de Elo; ajustada por penalidade() em 2006-2025 (150 a 180 em cada recorte)


def ja_rebaixados(con, temporada):
    """Clubes que nem vencendo tudo o que falta alcançam os 17 que já têm mais pontos."""
    t = pd.read_sql(f"SELECT clube, pontos, jogos FROM classificacao WHERE temporada = {temporada}", con)
    n = len(t)
    return {c for c, p, j in t.itertuples(index=False) if (t.pontos > p + 3 * (2 * (n - 1) - j)).sum() >= n - 3}
