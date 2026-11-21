"""Jogadores com todas as competições (2016-2026): Série A, Série B, copas, internacionais e estaduais.

1. Dificuldade de cada competição: o mesmo jogador, G+A/90 na competição x na Série A (pares de jogador)
2. Carreira completa: ranking de G+A/90 somando tudo, ajustado pela dificuldade, x ranking só da Série A
3. Elenco 2026 de Palmeiras, Flamengo e Corinthians: minutos e G+A por competição e participação nos gols do time

Uso: .venv/bin/python scripts/jogadores_todas.py  -> relatorios/jogadores_todas.md
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from destaques import funcao

ROOT = Path(__file__).resolve().parent.parent
FOCO = ["Palmeiras", "Flamengo", "Corinthians"]


def main():
    con = sqlite3.connect(ROOT / "data" / "brasileirao.db")
    a = pd.read_sql("""SELECT e.jogador_id, e.clube, e.partida_id AS jogo, e.minutos, e.gols, e.assistencias, e.titular, e.posicao,
                              p.temporada, 'Série A' AS competicao, p.gols_mandante + 0 AS gm, p.mandante, p.gols_visitante AS gv
                       FROM escalacoes_espn e JOIN partidas p USING (partida_id) WHERE p.temporada >= 2016 AND e.minutos > 0""", con)
    o = pd.read_sql("""SELECT e.jogador_id, e.clube, e.espn_id AS jogo, e.minutos, e.gols, e.assistencias, e.titular, e.posicao,
                              o.temporada, o.competicao, o.mandante_gols AS gm, o.mandante, o.visitante_gols AS gv
                       FROM outras_escalacoes e JOIN outras_partidas o USING (espn_id) WHERE o.temporada >= 2016 AND e.minutos > 0""", con)
    e = pd.concat([a, o], ignore_index=True).dropna(subset=["jogador_id"])
    e[["gols", "assistencias"]] = e[["gols", "assistencias"]].fillna(0)
    nomes = pd.read_sql("SELECT jogador_id, nome FROM jogadores", con).set_index("jogador_id").nome
    e["nome"] = e.jogador_id.map(nomes)
    # cobertura: gols dos jogadores ÷ gols dos placares. Abaixo de 80% a ESPN não registra a estatística individual.
    placar = pd.concat([
        pd.read_sql("SELECT 'Série A' AS competicao, SUM(gols_mandante + gols_visitante) AS g FROM partidas WHERE temporada >= 2016 AND (status IS NULL OR status = 'finished') AND espn_id IS NOT NULL", con),
        pd.read_sql("SELECT competicao, SUM(mandante_gols + visitante_gols) AS g FROM outras_partidas WHERE temporada >= 2016 AND espn_id IN (SELECT DISTINCT espn_id FROM outras_escalacoes) GROUP BY 1", con)])
    cob = (e.groupby("competicao").gols.sum() / placar.set_index("competicao").g).rename("cobertura")
    fora = sorted(cob[cob < 0.8].index)
    e = e[~e.competicao.isin(fora)]
    pos = e[e.titular.astype(bool)].assign(f=lambda d: d.posicao.map(funcao)).dropna(subset=["f"])
    pos = pos.groupby("jogador_id").f.agg(lambda s: s.value_counts().index[0])
    e["funcao"] = e.jogador_id.map(pos)
    s = []

    # 1. dificuldade relativa: pares jogador x competição com 900+ min na competição e na Série A
    g = e.groupby(["jogador_id", "competicao"]).agg(min=("minutos", "sum"), ga=("gols", "sum"), as_=("assistencias", "sum")).reset_index()
    g["ga90"] = (g.ga + g.as_) / g["min"] * 90
    sa = g[g.competicao == "Série A"].set_index("jogador_id")
    linhas = []
    for comp, gc in g[g.competicao != "Série A"].groupby("competicao"):
        x = gc.set_index("jogador_id").join(sa[["min", "ga90"]].add_suffix("_a"), how="inner")
        x = x[(x["min"] >= 900) & (x["min_a"] >= 900)]
        if len(x) < 15:
            continue
        w = np.minimum(x["min"], x["min_a"])
        fator = np.average(x.ga90, weights=w) / np.average(x.ga90_a, weights=w)
        linhas.append({"competição": comp, "jogadores comparados": len(x), "G+A/90 lá": np.average(x.ga90, weights=w),
                       "G+A/90 na Série A": np.average(x.ga90_a, weights=w), "fator (lá ÷ Série A)": fator})
    fat = pd.DataFrame(linhas).sort_values("fator (lá ÷ Série A)", ascending=False)
    fator = dict(zip(fat["competição"], fat["fator (lá ÷ Série A)"])) | {"Série A": 1.0}
    s.append("## 0. Cobertura dos dados por competição\n\nGols registrados nos jogadores ÷ gols dos placares (2016–2026). "
             f"Ficam fora das estatísticas individuais as competições abaixo de 80%: {', '.join(fora) or 'nenhuma'}.\n\n"
             + cob.sort_values(ascending=False).map(lambda v: f"{v:.0%}").to_frame().to_markdown())
    s.append("## 1. Quão difícil é cada competição\n\nMesmo jogador, com 900+ minutos na competição e na Série A (2016–2026). "
             "Fator acima de 1 = ele produz mais lá que na Série A (rivais mais fracos).\n\n" + fat.round(2).to_markdown(index=False))

    # 2. carreira completa ajustada
    e["peso"] = e.competicao.map(fator).fillna(1.0)
    c = e.groupby("jogador_id").agg(nome=("nome", "first"), funcao=("funcao", "first"),
                                    clubes=("clube", lambda x: ", ".join(x.value_counts().index[:2])), min=("minutos", "sum"),
                                    ga=("gols", "sum"), as_=("assistencias", "sum"),
                                    ga_aj=("gols", lambda x: (x / e.loc[x.index, "peso"]).sum()),
                                    as_aj=("assistencias", lambda x: (x / e.loc[x.index, "peso"]).sum()),
                                    comps=("competicao", "nunique")).reset_index()
    c["ga90_aj"] = (c.ga_aj + c.as_aj) / c["min"] * 90
    sa_r = sa.assign(rank_a=sa.ga90.where(sa["min"] >= 5000).rank(ascending=False))
    c = c.join(sa_r[["rank_a"]], on="jogador_id")
    top = c[(c["min"] >= 8000) & c.funcao.isin(["Atacante", "Meio-campo"])].sort_values("ga90_aj", ascending=False).head(15)
    top["posição só na Série A"] = top.rank_a.map(lambda v: "–" if pd.isna(v) else f"{int(v)}º")
    top["minutos"] = top["min"].astype(int)
    s.append("## 2. Carreira completa (todas as competições, ajustadas pela dificuldade; 8.000+ minutos)\n\n"
             "Gols e assistências de cada competição divididos pelo fator acima, para não premiar quem joga muito estadual.\n\n"
             + top[["nome", "funcao", "clubes", "minutos", "comps", "ga90_aj", "posição só na Série A"]]
             .rename(columns={"comps": "competições", "ga90_aj": "G+A/90 ajustado"}).round(2).to_markdown(index=False))

    # 3. elencos 2026 dos clubes em foco
    for clube in FOCO:
        d = e[(e.clube == clube) & (e.temporada == 2026)]
        if d.empty:
            continue
        # gols do time nos jogos em que o jogador esteve em campo
        gols_time = {}
        for jg, x in d.groupby("jogo"):
            r = x.iloc[0]
            gols_time[jg] = r.gm if r.mandante == clube else r.gv
        d = d.assign(gols_time=d.jogo.map(gols_time))
        t = d.groupby("jogador_id").agg(nome=("nome", "first"), funcao=("funcao", "first"), jogos=("jogo", "nunique"),
                                        min=("minutos", "sum"), ga=("gols", "sum"), as_=("assistencias", "sum"),
                                        gols_time=("gols_time", "sum")).reset_index()
        comp = d.pivot_table(index="jogador_id", columns="competicao", values="minutos", aggfunc="sum").fillna(0)
        t["onde jogou (minutos)"] = t.jogador_id.map(lambda i: ", ".join(f"{k} {int(v)}" for k, v in comp.loc[i].sort_values(ascending=False).items() if v > 0))
        t["participação nos gols"] = (t.ga + t.as_) / t.gols_time.replace(0, np.nan)
        t = t.sort_values("min", ascending=False).head(14)
        t["participação nos gols"] = t["participação nos gols"].map(lambda v: "–" if pd.isna(v) else f"{v:.0%}")
        t["minutos"] = t["min"].astype(int)
        t["G+A"] = (t.ga + t.as_).astype(int)
        comps = ", ".join(sorted(d.competicao.unique()))
        s.append(f"## 3. {clube} em 2026 ({comps})\n\n`participação nos gols` = gols + assistências do jogador ÷ gols do time nos jogos em que ele atuou.\n\n"
                 + t[["nome", "funcao", "jogos", "minutos", "G+A", "participação nos gols", "onde jogou (minutos)"]].to_markdown(index=False))

    (ROOT / "relatorios" / "jogadores_todas.md").write_text(
        "# Jogadores em todas as competições, 2016–2026\n\nGerado por `scripts/jogadores_todas.py` (ESPN: Série A, Série B, Copa do Brasil, "
        "Libertadores, Sul-Americana, Paulista, Carioca, Gaúcho, Mineiro e Copa do Nordeste).\n\n" + "\n\n".join(s) + "\n")
    print("\n\n".join(s)[:3500])


if __name__ == "__main__":
    main()
