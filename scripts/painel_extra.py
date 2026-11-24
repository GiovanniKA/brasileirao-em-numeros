"""Dados extras do painel: ficha e comparador de jogadores, elencos de 2026, mercado e outras competições.

Rode depois de historias.py (scripts/atualizar.py faz a ordem). Saídas em data/processed/painel/*.csv
"""
import gzip
import json
import os
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from historias import gols_com_contexto

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "painel"
RAW = ROOT / "data" / "raw" / "espn_outras"
CACHE = ROOT / "data" / "processed" / "outras_fases.csv"
LIGA = {"Série B": "bra.2", "Copa do Brasil": "bra.copa_do_brazil", "Libertadores": "conmebol.libertadores", "Sul-Americana": "conmebol.sudamericana",
        "Paulista": "bra.camp.paulista", "Carioca": "bra.camp.carioca", "Mineiro": "bra.camp.mineiro", "Gaúcho": "bra.camp.gaucho", "Copa do Nordeste": "bra.copa_do_nordeste"}
PAPEL_P = ["p_ds90", "p_g90", "p_a90", "p_alvo90", "p_fs90", "p_pg90", "p_part", "p_impacto", "p_defesa_rel", "p_uso", "p_gs90", "p_cart90", "p_pctdef"]


def fases(con) -> pd.DataFrame:
    """Fase (nome da ESPN) e vencedor de cada jogo das outras competições. Lê só os jogos novos ou ainda abertos."""
    j = pd.read_sql("SELECT espn_id, competicao, encerrado FROM outras_partidas", con)
    velho = pd.read_csv(CACHE, dtype={"espn_id": str}) if CACHE.exists() else pd.DataFrame(columns=["espn_id", "fase", "vencedor_espn", "ids", "vencedor_id"])
    feitos = set(velho.espn_id.astype(str)) if len(velho) else set()  # jogo encerrado já lido não muda
    novos = []
    for eid, comp, enc in j.itertuples(index=False):
        eid = str(eid)
        if eid in feitos and enc:
            continue
        p = RAW / LIGA.get(comp, "") / "summary" / f"{eid}.json.gz"
        if not p.exists():
            continue
        h = json.load(gzip.open(p))["header"]
        nome = h.get("season", {}).get("name", "")
        venc = [c["team"]["displayName"] for c in h["competitions"][0]["competitors"] if c.get("winner")]
        novos.append({"espn_id": eid, "fase": nome.split(",")[-1].strip() if "," in nome else "", "vencedor_espn": venc[0] if venc else None,
                      "ids": "|".join(c["team"]["id"] for c in h["competitions"][0]["competitors"]),
                      "vencedor_id": next((c["team"]["id"] for c in h["competitions"][0]["competitors"] if c.get("winner")), None)})
    novo = pd.DataFrame(novos)
    if len(novo):
        velho = pd.concat([velho[~velho.espn_id.isin(novo.espn_id)], novo])
    velho.to_csv(CACHE, index=False)
    return velho


def outras(con, br: set) -> None:
    j = pd.read_sql("""SELECT espn_id, competicao, temporada, substr(data_hora_utc, 1, 10) AS data, mandante, visitante,
                              mandante_gols AS gm, visitante_gols AS gv, status FROM outras_partidas""", con)
    j["espn_id"] = j.espn_id.astype(str)
    f = fases(con)
    j = j.merge(f[["espn_id", "fase", "vencedor_id"]], on="espn_id", how="left")
    # quem venceu: pelo placar; empate decidido nos pênaltis pela marca de vencedor da ESPN (lado do mandante = 1º id)
    ids = f.set_index("espn_id").ids.str.split("|").str[0]
    j["venc"] = np.where(j.gm > j.gv, j.mandante, np.where(j.gv > j.gm, j.visitante, None))
    pen = j.status.astype(str).str.contains("PEN") & j.vencedor_id.notna()
    vid = pd.to_numeric(j.vencedor_id, errors="coerce")
    mid = pd.to_numeric(j.espn_id.map(ids), errors="coerce")
    j.loc[pen, "venc"] = np.where(vid[pen] == mid[pen], j.loc[pen, "mandante"], j.loc[pen, "visitante"])
    j["pen"] = pen
    jogado = j.gm.notna()
    # campeões: a(s) partida(s) da fase "Final" (ida e volta somadas); Série B pela tabela
    camp = []
    fase = j.fase.fillna("")
    eh_final = fase.str.contains(r"(?:^|[- ])Finals?$") & ~fase.str.contains("Guanabara|Rio|Río|Inconfid")
    for (comp, ano), d in j[jogado & (j.competicao != "Série B")].groupby(["competicao", "temporada"]):
        d = d.sort_values("data")
        fin = d[eh_final.loc[d.index]]
        if len(fin):
            d = fin
        elif comp == "Copa do Brasil" and not (j[(j.competicao == comp) & (j.temporada == ano)].gm.isna().any()):
            pass  # sem nome de fase: a última partida (e a ida, se for o mesmo confronto) é a final
        else:
            continue
        a, b = d.mandante.iloc[-1], d.visitante.iloc[-1]
        d = d[(d.mandante.isin([a, b])) & (d.visitante.isin([a, b]))].tail(2)
        ga = ((d.mandante == a) * d.gm + (d.visitante == a) * d.gv).sum()
        gb = ((d.mandante == b) * d.gm + (d.visitante == b) * d.gv).sum()
        c = a if ga > gb else b if gb > ga else d.venc.iloc[-1]
        if c is None or pd.isna(c) or c == "":
            continue
        dt = pd.Timestamp(d.data.iloc[-1])  # o ano da ESPN às vezes é o da edição anterior; vale o da final (final em jan/fev conta no ano anterior)
        camp.append({"competicao": comp, "temporada": dt.year - (dt.month <= 3), "campeao": c, "vice": b if c == a else a,
                     "final": " / ".join(f"{m} {int(x)}×{int(y)} {v}" + (" (pên.)" if p else "") for m, x, y, v, p in zip(d.mandante, d.gm, d.gv, d.visitante, d.pen))})
    sb = pd.read_csv(OUT / "serie_b.csv")
    sb = sb[sb.temporada < sb.temporada.max()] if sb.jogos.min() < 38 else sb
    for ano, d in sb.groupby("temporada"):
        d = d.sort_values("posicao")
        camp.append({"competicao": "Série B", "temporada": ano, "campeao": d.clube.iloc[0], "vice": d.clube.iloc[1],
                     "final": "Subiram: " + ", ".join(d.clube.iloc[:4])})
    pd.DataFrame(camp).sort_values(["competicao", "temporada"]).to_csv(OUT / "copas_campeoes.csv", index=False)

    # desempenho de cada clube brasileiro em cada competição
    lados = pd.concat([j[jogado].assign(clube=j.mandante, gp=j.gm, gc=j.gv), j[jogado].assign(clube=j.visitante, gp=j.gv, gc=j.gm)])
    lados = lados[lados.clube.isin(br)]
    lados["v"], lados["e"] = (lados.gp > lados.gc), (lados.gp == lados.gc)
    cl = lados.groupby(["competicao", "clube"]).agg(temporadas=("temporada", "nunique"), jogos=("v", "size"), vitorias=("v", "sum"), empates=("e", "sum"),
                                                     gols_pro=("gp", "sum"), gols_contra=("gc", "sum")).reset_index()
    cl["aproveitamento"] = (100 * (3 * cl.vitorias + cl.empates) / (3 * cl.jogos)).round(1)
    cp = pd.DataFrame(camp)
    cl["titulos"] = [int(((cp.competicao == c) & (cp.campeao == k)).sum()) for c, k in zip(cl.competicao, cl.clube)]
    cl["finais"] = [int(((cp.competicao == c) & ((cp.campeao == k) | (cp.vice == k))).sum()) for c, k in zip(cl.competicao, cl.clube)]
    cl.astype({"gols_pro": int, "gols_contra": int, "vitorias": int, "empates": int}).to_csv(OUT / "copas_clubes.csv", index=False)

    # jogos dos clubes brasileiros (para o clube escolhido)
    jj = j[j.mandante.isin(br) | j.visitante.isin(br)].copy()
    jj["placar"] = np.where(jj.gm.notna(), jj.gm.fillna(0).astype(int).astype(str) + "×" + jj.gv.fillna(0).astype(int).astype(str) + np.where(jj.pen, " (pên.)", ""), "")
    jj[["competicao", "temporada", "data", "fase", "mandante", "visitante", "placar", "venc"]].sort_values("data").to_csv(OUT / "copas_jogos.csv", index=False)

    # artilheiros por competição e ano
    g = pd.read_sql("""SELECT e.competicao, p.temporada, e.clube, j.nome, COUNT(*) AS gols FROM outras_eventos e
                       JOIN outras_partidas p ON p.espn_id = e.espn_id JOIN jogadores j ON j.jogador_id = e.jogador_id
                       WHERE e.gol = 1 AND e.tipo <> 'own-goal' AND COALESCE(e.penalti_disputa, 0) = 0 GROUP BY 1, 2, 3, 4""", con)
    g = g.sort_values(["competicao", "temporada", "gols"], ascending=[True, True, False])
    g[g.groupby(["competicao", "temporada"]).cumcount() < 10].to_csv(OUT / "copas_artilheiros.csv", index=False)


def jogadores(con) -> None:
    info = pd.read_sql("""SELECT jogador_id, nome, nascimento, nacionalidade, posicao_detalhada AS posicao, altura_cm, pe,
                                 ROUND(valor_mercado_eur / 1e6, 1) AS valor_mi, ROUND(maior_valor_mercado_eur / 1e6, 1) AS maior_valor_mi FROM jogadores""", con)
    jt = pd.read_sql("""SELECT jogador_id, temporada, clube, jogos, titular, minutos, gols, assistencias, chutes, amarelos, vermelhos
                        FROM jogador_temporada WHERE minutos > 0""", con)
    ij = pd.read_sql("SELECT * FROM indice_jogador", con)
    keep = ["jogador_id", "temporada", "clube", "funcao", "indice", "impacto", "uso", "pg", "ds90", "alertas"] + [c for c in PAPEL_P if c in ij.columns]
    f = jt.merge(ij[keep], on=["jogador_id", "temporada", "clube"], how="left")
    f["uso"] = (100 * f.uso).round()
    f[["indice", "impacto", "ds90"]] = f[["indice", "impacto", "ds90"]].round({"indice": 0, "impacto": 2, "ds90": 2})
    f.to_csv(OUT / "fichas.csv", index=False)
    # outras competições por jogador e temporada (só quem jogou a Série A)
    oc = pd.read_sql("""SELECT jogador_id, temporada, competicao, clube, jogos, minutos, gols, assistencias FROM jogador_temporada_todas
                        WHERE competicao <> 'Série A' AND minutos > 0""", con)
    oc[oc.jogador_id.isin(jt.jogador_id)].to_csv(OUT / "fichas_copas.csv", index=False)
    tot = jt.groupby("jogador_id").agg(temporadas=("temporada", "nunique"), gols_a=("gols", "sum"), minutos_a=("minutos", "sum")).reset_index()
    princ = jt.groupby(["jogador_id", "clube"]).minutos.sum().reset_index().sort_values("minutos").drop_duplicates("jogador_id", keep="last").set_index("jogador_id").clube
    tot["clube_principal"] = tot.jogador_id.map(princ)
    tot = tot.merge(jt.groupby("jogador_id").temporada.agg(de="min", ate="max").reset_index(), on="jogador_id")
    info = info.merge(tot, on="jogador_id")
    info[info.minutos_a >= 90].to_csv(OUT / "jogadores_info.csv", index=False)
    # mapa de gols (2010+, sem pênaltis): metros a partir do gol, como em historias.py
    G = gols_com_contexto(con)
    xy = G[G.proprio & G.x.notna() & (G.x > 0) & (G.tipo != "penalty---scored")].copy()
    fr = xy.x <= 1
    xy["dist"] = np.where(fr, xy.x * 11 / 0.236, (100 - xy.x) * 11 / 11.5).round(1)
    xy["lat"] = np.where(fr, (xy.y - 0.5) * 68, (xy.y - 50) * 0.68).round(1)
    xy["cabeca"] = (xy.tipo == "goal---header").astype(int)
    xy = xy[(xy.dist >= 0) & (xy.dist <= 45) & (xy.lat.abs() <= 34)]
    xy[["jogador_id", "temporada", "clube", "minuto", "dist", "lat", "cabeca", "pontos_gerados"]].to_csv(OUT / "gols_mapa.csv", index=False)

    # elencos de 2026 e rodízio
    e = pd.read_sql("""SELECT e.partida_id, e.clube, e.jogador_id, e.titular, e.minutos, p.data FROM escalacoes_espn e JOIN partidas p USING (partida_id)
                       WHERE p.temporada = 2026 AND p.status = 'finished'""", con)
    el = f[f.temporada == 2026].merge(info[["jogador_id", "nome", "nascimento", "posicao"]], on="jogador_id", how="left")
    el["idade"] = ((pd.Timestamp("2026-11-20") - pd.to_datetime(el.nascimento, errors="coerce")).dt.days / 365.25).round(0)
    el[["clube", "jogador_id", "nome", "idade", "posicao", "funcao", "jogos", "titular", "minutos", "gols", "assistencias", "uso", "impacto", "indice", "alertas"]] \
        .sort_values(["clube", "minutos"], ascending=[True, False]).to_csv(OUT / "elenco26.csv", index=False)
    tit = e[e.titular.astype(bool)].sort_values("data")
    linhas = []
    for c, d in tit.groupby("clube"):
        xis = d.groupby(["data", "partida_id"]).jogador_id.apply(frozenset)
        trocas = [len(a - b) for a, b in zip(xis.iloc[1:], xis.iloc[:-1])]
        m = el[el.clube == c]
        linhas.append({"clube": c, "jogos": len(xis), "escalacoes_diferentes": len(set(xis)), "trocas_por_jogo": round(float(np.mean(trocas)), 1) if trocas else None,
                       "jogadores_usados": int(e[(e.clube == c) & (e.minutos > 0)].jogador_id.nunique()),
                       "idade_media": round(float(np.average(m.idade.fillna(m.idade.mean()), weights=m.minutos)), 1) if len(m) else None})
    pd.DataFrame(linhas).to_csv(OUT / "rodizio26.csv", index=False)

    # mercado: contratações com valor (Transfermarkt) e o que o jogador rendeu no clube novo
    tr = pd.read_sql("""SELECT t.jogador_id, t.nome, t.de_clube, m.para_clube AS clube, t.data, t.valor_eur FROM movimentacoes m
                        JOIN transferencias t ON t.jogador_id = m.jogador_id AND t.data = m.data_transferencia_tm WHERE t.valor_eur >= 5e5""", con)
    tr["ano"] = tr.data.str[:4].astype(int)
    pgc = ij.groupby(["jogador_id", "clube"])
    rend = []
    for r in tr.itertuples(index=False):
        d = f[(f.jogador_id == r.jogador_id) & (f.clube == r.clube) & (f.temporada >= r.ano)]
        k = ij[(ij.jogador_id == r.jogador_id) & (ij.clube == r.clube) & (ij.temporada >= r.ano)]
        rend.append({"temporadas": d.temporada.nunique(), "minutos": int(d.minutos.sum()), "gols": int(d.gols.sum()), "assistencias": int(d.assistencias.sum()),
                     "indice_medio": round(float(np.average(k.indice, weights=k["min"]))) if len(k) else None, "pontos_gerados": int(k.pg.sum()) if len(k) else 0})
    tr = pd.concat([tr.reset_index(drop=True), pd.DataFrame(rend)], axis=1)
    tr["valor_mi"] = (tr.pop("valor_eur") / 1e6).round(1)
    tr["nome"] = tr.jogador_id.map(info.set_index("jogador_id").nome).fillna(tr.nome)
    tr.sort_values("data", ascending=False).drop_duplicates(["jogador_id", "clube", "data"]).to_csv(OUT / "mercado.csv", index=False)


def main():
    con = sqlite3.connect(os.environ.get("BRASILEIRAO_DB", ROOT / "data" / "brasileirao.db"))
    br = set(pd.read_sql("SELECT clube FROM classificacao", con).clube) | set(pd.read_csv(OUT / "serie_b.csv").clube)
    outras(con, br)
    jogadores(con)
    for f in ["copas_campeoes", "copas_clubes", "copas_jogos", "copas_artilheiros", "fichas", "fichas_copas", "jogadores_info", "gols_mapa", "elenco26", "rodizio26", "mercado"]:
        p = OUT / f"{f}.csv"
        print(f"{p.name:24} {sum(1 for _ in p.open()) - 1:>6} linhas  {p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
