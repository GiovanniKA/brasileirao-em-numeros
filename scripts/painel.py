"""Exporta os dados do painel (dashboard) em CSVs pequenos: data/processed/painel/*.csv

Rode depois de elo.py, simular.py, jogadores.py e prever.py (scripts/atualizar.py faz a ordem).
"""
import json
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "painel"
FOCO = ["Palmeiras", "Flamengo", "Corinthians"]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ROOT / "data" / "brasileirao.db")

    s = pd.read_sql("""SELECT s.clube, c.posicao, s.pontos_hoje, s.jogos_restantes, s.pontos_medio,
                              s.titulo, s.top4, s.top6, s.rebaixamento
                       FROM simulacao s JOIN classificacao c ON c.clube = s.clube AND c.temporada = s.temporada
                       ORDER BY c.posicao""", con)
    for c in ["titulo", "top4", "top6", "rebaixamento"]:
        s[c] = (100 * s[c]).round(1)  # em %
    s.to_csv(OUT / "simulacao.csv", index=False)

    p = pd.read_sql("SELECT * FROM previsoes", con)
    p = p[~p.data_hora_utc.str.startswith("2026-02")]  # adiados (sem data nova) ficam de fora
    for c in ["p_casa", "p_empate", "p_fora", "mkt_casa", "mkt_empate", "mkt_fora"]:
        p[c] = (100 * p[c]).round(1)
    p["jogo"] = p.mandante + " × " + p.visitante
    p[["espn_id", "data_hora_utc", "jogo", "mandante", "visitante", "fonte", "p_casa", "p_empate", "p_fora",
       "mkt_casa", "mkt_empate", "mkt_fora"]].sort_values("data_hora_utc").to_csv(OUT / "previsoes.csv", index=False)

    e = pd.read_sql("""SELECT p.data, l.mandante, l.visitante, l.elo_mandante, l.elo_visitante
                       FROM elo l JOIN partidas p USING (partida_id) WHERE l.temporada >= 2006""", con)
    longa = pd.concat([e[["data", "mandante", "elo_mandante"]].set_axis(["data", "clube", "elo"], axis=1),
                       e[["data", "visitante", "elo_visitante"]].set_axis(["data", "clube", "elo"], axis=1)])
    longa = longa[longa.clube.isin(FOCO)]
    longa["mes"] = longa.data.str[:7]
    m = longa.sort_values("data").groupby(["clube", "mes"]).elo.last().round(0).reset_index()
    m["data"] = m.mes + "-01"
    m[["clube", "data", "elo"]].to_csv(OUT / "elo_foco.csv", index=False)

    j = json.loads((ROOT / "data" / "processed" / "jogadores_painel.json").read_text())
    por90, elenco, contr = [], [], []
    for c in FOCO:
        d = j["clubes"][c]
        por90 += [dict(clube=c, **r) for r in d["por90"][:10]]
        elenco += [dict(clube=c, **r) for r in d["elenco_2026"]]
        contr += [dict(clube=c, **r) for r in d["contratacoes"]]
    pd.DataFrame(por90).assign(ga90=lambda x: x.ga90.round(2)).to_csv(OUT / "jogadores_ga90.csv", index=False)
    pd.DataFrame(elenco).astype({"minutos": int, "gols": int, "assist": int}).to_csv(OUT / "elenco_2026.csv", index=False)
    c = pd.DataFrame(contr)
    c = c.assign(ga90_antes=c.ga90_antes.round(2), ga90_depois=c.ga90_depois.round(2),
                 uso_depois=(100 * c.uso_depois).round(0), valor_mi_eur=c.valor_mi_eur.round(1))
    c[["clube", "nome", "posicao", "de", "chegada", "valor_mi_eur", "ga90_antes", "ga90_depois", "uso_depois", "jogos_depois"]] \
        .sort_values(["clube", "chegada"], ascending=[True, False]).to_csv(OUT / "contratacoes.csv", index=False)
    for f in sorted(OUT.glob("*.csv")):
        print(f"{f.name:22} {sum(1 for _ in f.open()) - 1:>5} linhas  {f.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
