"""Dados do FotMob e do Transfermarkt para o painel (fonte citada no painel: FotMob, Transfermarkt).

Saídas em data/processed/painel/:
- xg_times.csv: por time e ano, gols e xG a favor e contra (sem gol contra), e a diferença gols - xG.
- chutes_jog.csv: chutes de cada jogador ligado (x, y em metros num campo 105 x 68, xG, gol), para o mapa da ficha.
- lesionados.csv: última coleta de lesionados, com o nosso jogador_id e clube.
"""
import os
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from base_jogadores import clube, ligar_ano  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
OUT = PROC / "painel"


def main():
    con = sqlite3.connect(os.environ.get("BRASILEIRAO_DB", ROOT / "data" / "brasileirao.db"))
    c = pd.read_csv(PROC / "fotmob_chutes.csv")
    c["time"] = [(ca if t == ci else fo) for t, ci, ca, fo in zip(c.time_id, c.casa_id, c.casa, c.fora)]
    c["rival"] = [(fo if t == ci else ca) for t, ci, ca, fo in zip(c.time_id, c.casa_id, c.casa, c.fora)]
    c["clube"], c["rival_clube"] = c.time.map(clube), c.rival.map(clube)
    jogos = pd.concat([c[["temporada", "jogo_id", "clube"]], c[["temporada", "jogo_id", "rival_clube"]].rename(columns={"rival_clube": "clube"})]).drop_duplicates()
    jogos = jogos.groupby(["temporada", "clube"]).size().rename("jogos")
    pro = c[~c.contra].groupby(["temporada", "clube"]).agg(gols=("gol", "sum"), xg=("xg", "sum"), chutes=("xg", "size"),
                                                          xg_sem_pen=("xg", lambda s: s[c.loc[s.index, "situacao"] != "Penalty"].sum()))
    con_ = c[~c.contra].groupby(["temporada", "rival_clube"]).agg(gols_sofridos=("gol", "sum"), xg_contra=("xg", "sum")).rename_axis(["temporada", "clube"])
    gc = c[c.contra].groupby(["temporada", "rival_clube"]).size().rename("gols_contra_a_favor").rename_axis(["temporada", "clube"])  # gol contra do rival
    t = pd.concat([jogos, pro, con_, gc], axis=1).fillna(0).reset_index()
    t["saldo_xg"] = t.xg - t.xg_contra
    t["finalizacao"] = t.gols - t.xg            # positivo: marcou mais do que as chances indicavam
    t["goleiro_defesa"] = t.xg_contra - t.gols_sofridos  # positivo: sofreu menos do que as chances indicavam
    t.round(2).to_csv(OUT / "xg_times.csv", index=False)

    nossos = pd.read_sql("""SELECT DISTINCT t.jogador_id, t.temporada, t.clube, j.nome FROM jogador_temporada t JOIN jogadores j USING (jogador_id)
                            WHERE t.minutos > 0 AND t.temporada >= 2020""", con)
    j = c[~c.contra].drop_duplicates(["temporada", "jogador_fm", "clube"])[["temporada", "jogador_fm", "nome", "clube"]]
    j["jogador_id"] = pd.concat([ligar_ano(g, nossos, ano) for ano, g in j.groupby("temporada")])
    c = c.merge(j[["temporada", "jogador_fm", "clube", "jogador_id"]], on=["temporada", "jogador_fm", "clube"], how="left")
    s = c[c.jogador_id.notna() & ~c.contra][["jogador_id", "temporada", "jogo_id", "clube", "rival_clube", "minuto", "x", "y", "xg", "gol", "situacao", "parte", "tipo"]]
    s.assign(jogador_id=s.jogador_id.astype(int), x=s.x.round(1), y=s.y.round(1), xg=s.xg.round(3)).to_csv(OUT / "chutes_jog.csv", index=False)

    les = pd.read_csv(PROC / "lesionados.csv")
    les = les[les.data_coleta == les.data_coleta.max()].copy()
    les["clube_nosso"] = les.clube.map(lambda n: clube({"São Paulo FC": "Sao Paulo", "SC Internacional": "Internacional", "CR Vasco da Gama": "Vasco",
                                                         "Santos FC": "Santos", "Coritiba FC": "Coritiba", "CR Flamengo": "Flamengo", "SE Palmeiras": "Palmeiras",
                                                         "Grêmio FBPA": "Gremio", "EC Bahia": "Bahia", "EC Vitória": "Vitoria", "Fluminense FC": "Fluminense",
                                                         "Botafogo FR": "Botafogo-RJ", "SC Corinthians": "Corinthians", "Clube do Remo": "Remo",
                                                         "Mirassol FC": "Mirassol", "Cruzeiro EC": "Cruzeiro", "Club Athletico Paranaense": "Athletico-PR",
                                                         "Clube Atlético Mineiro": "Atletico-MG", "Red Bull Bragantino": "Bragantino"}.get(n, n)))
    les.to_csv(OUT / "lesionados.csv", index=False)
    print(t[t.temporada == t.temporada.max()].sort_values("saldo_xg", ascending=False)[["clube", "jogos", "gols", "xg", "gols_sofridos", "xg_contra", "finalizacao"]].head(8).to_string())
    print(len(s), "chutes ligados;", les.clube_nosso.value_counts().to_dict())


if __name__ == "__main__":
    main()
