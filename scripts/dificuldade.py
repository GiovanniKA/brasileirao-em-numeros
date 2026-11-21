"""Escalação provável e fator de dificuldade (0-100) de cada jogo da Série A.

1. Escalação provável: prevê, dias antes, a força da escalação (índice de titulares regulares, ~11 = time
   titular completo) a partir do calendário: dias até o próximo jogo de outra competição e qual é (Libertadores,
   Copa do Brasil, Sul-Americana, estadual; mata-mata no 2º semestre), descanso, jogos em 14 dias, rodada e se o
   clube ainda briga por algo na tabela.
2. Modelo de jogo: Elo v2 (com mando) + escalação provável dos dois lados + desgaste, numa camada de Poisson.
   Testado como sempre: 2016-2025, cada temporada prevista só com o passado.
3. Dificuldade: 100 x (1 - pontos esperados / 3) para cada clube em cada jogo. 0 = vitória certa, 100 = derrota certa.
   Decomposta em: força do rival e mando, escalação (própria e do rival) e desgaste.

Uso: .venv/bin/python scripts/dificuldade.py -> relatorios/dificuldade.md, tabela `dificuldade` no banco
"""
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

import elo as E
import elo2 as V
import experimentos as X

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
TESTE = range(2016, 2026)
FOCO = ["Palmeiras", "Flamengo", "Corinthians"]


def jogos(con):
    """Série A 2013-2026 (encerrados e futuros) com Elo v2 pré-jogo."""
    p = pd.read_sql("""SELECT partida_id, temporada, rodada, data, data_hora_utc, mandante, visitante, espn_id,
                              gols_mandante AS gm, gols_visitante AS gv, status
                       FROM partidas WHERE temporada >= 2013 AND (status IS NULL OR status IN ('finished', 'notstarted'))""", con)
    p["fim"] = p.status.fillna("finished") == "finished"
    m2 = json.load(open(PROC / "modelo2.json"))
    jv = V.carregar(con)
    prm = {**V.PADRAO, "K": m2["K"], "reg": m2["regressao"], "pesos": m2["pesos"], "H": m2["mando"]}
    rm, rv, h, est = V.rodar(jv, **prm)
    jv = jv.assign(x_elo=(rm + h - rv) / 400)
    p = p.merge(jv[jv.competicao == "Série A"][["espn_id", "x_elo"]].dropna(subset=["espn_id"]), on="espn_id", how="left")
    fut = ~p.fim
    R = est["R"]
    p.loc[fut, "x_elo"] = [(R.get(m, 1500) + m2["mando"] - R.get(v, 1500)) / 400 for m, v in zip(p.mandante[fut], p.visitante[fut])]
    p["res"] = np.select([p.gm > p.gv, p.gm == p.gv], [0, 1], 2)
    return p.sort_values(["data", "partida_id"]).reset_index(drop=True), m2


def contexto_calendario(con, p):
    """Por clube e jogo: dias até o próximo jogo de outra competição, qual é, e desgaste."""
    cl = pd.read_sql("SELECT clube, espn_id FROM clubes", con).astype(str)
    id2 = dict(zip(cl.espn_id, cl.clube))
    o = pd.read_csv(PROC / "calendario_outras.csv", dtype=str)
    o["dt"] = pd.to_datetime(o.data_hora_utc, format="ISO8601", utc=True).dt.tz_localize(None).dt.normalize()
    outras = pd.concat([o.assign(clube=o.time1_espn_id.map(id2)), o.assign(clube=o.time2_espn_id.map(id2))]).dropna(subset=["clube"])
    mm = outras.dt.dt.month
    outras["importante"] = outras.competicao.isin(["Libertadores", "Copa do Brasil", "Sul-Americana"]) & (mm >= 7)  # mata-mata
    outras["libert"] = outras.competicao == "Libertadores"
    p["dt"] = pd.to_datetime(p.data_hora_utc, format="ISO8601", utc=True).dt.tz_localize(None).dt.normalize()
    p["dt"] = p.dt.fillna(pd.to_datetime(p.data))
    serie = pd.concat([p[["partida_id", "mandante", "dt"]].set_axis(["partida_id", "clube", "dt"], axis=1),
                       p[["partida_id", "visitante", "dt"]].set_axis(["partida_id", "clube", "dt"], axis=1)])
    todos = pd.concat([serie.assign(outra=False), outras[["clube", "dt", "importante", "libert"]].assign(outra=True)]).sort_values(["clube", "dt"])
    lin = []
    for clube, g in todos.groupby("clube"):
        d = g.dt.values
        ou = g[g.outra.astype(bool)]
        for pid, t in zip(g.partida_id[~g.outra.astype(bool)], g.dt[~g.outra.astype(bool)]):
            t64 = np.datetime64(t)
            prev = d[d < t64]
            prox = ou[ou.dt > t]
            lin.append({"partida_id": pid, "clube": clube,
                        "descanso": min(10, (t64 - prev.max()) / np.timedelta64(1, "D")) if len(prev) else 10,
                        "jogos_14d": ((d < t64) & (d >= t64 - np.timedelta64(14, "D"))).sum(),
                        "dias_prox_outra": min(14, (prox.dt.iloc[0] - t).days) if len(prox) else 14,
                        "prox_importante": float(prox.importante.iloc[0]) if len(prox) and (prox.dt.iloc[0] - t).days <= 10 else 0.0,
                        "prox_libert": float(prox.libert.iloc[0]) if len(prox) and (prox.dt.iloc[0] - t).days <= 10 else 0.0})
    return pd.DataFrame(lin).drop_duplicates(["partida_id", "clube"])


def em_jogo(p):
    """Antes de cada jogo: distância (em jogos de vantagem) do clube para o líder, para o 6º e para o Z4."""
    out = {}
    for t, g in p.groupby("temporada"):
        pts, jg = {}, {}
        for pid, m, v, gm, gv, fim in zip(g.partida_id, g.mandante, g.visitante, g.gm, g.gv, g.fim):
            tab = sorted(pts.values(), reverse=True) + [0] * 20
            for c in (m, v):
                rest = 3 * max(1, 38 - jg.get(c, 0))
                pc = pts.get(c, 0)
                out[(pid, c)] = ((tab[0] - pc) / rest, (tab[5] - pc) / rest, (pc - tab[16]) / rest, jg.get(c, 0))
            if fim:
                for c, gp, gc in ((m, gm, gv), (v, gv, gm)):
                    pts[c] = pts.get(c, 0) + (3 if gp > gc else 1 if gp == gc else 0)
                    jg[c] = jg.get(c, 0) + 1
    return out


def main():
    con = sqlite3.connect(E.DB)
    p, m2 = jogos(con)
    cal = contexto_calendario(con, p)
    ctx = em_jogo(p)
    idx = X.indice_escalacao(con)
    for lado, col in (("m", "mandante"), ("v", "visitante")):
        c = p[["partida_id", col]].merge(cal, left_on=["partida_id", col], right_on=["partida_id", "clube"], how="left")
        for f in ("descanso", "jogos_14d", "dias_prox_outra", "prox_importante", "prox_libert"):
            p[f"{f}_{lado}"] = c[f].values
        e = p[["partida_id", col]].merge(idx, left_on=["partida_id", col], right_on=["partida_id", "clube"], how="left")
        p[f"esc_{lado}"] = e.idx.values
        k = [ctx.get((pid, cc), (np.nan,) * 4) for pid, cc in zip(p.partida_id, p[col])]
        p[f"gap_lider_{lado}"], p[f"gap_g6_{lado}"], p[f"folga_z4_{lado}"], p[f"jogos_{lado}"] = zip(*k)

    # ---------------- 1. escalação provável (uma linha por clube e jogo)
    feats = ["descanso", "jogos_14d", "dias_prox_outra", "prox_importante", "prox_libert", "gap_lider", "gap_g6", "folga_z4", "jogos", "casa"]
    linhas = []
    for lado in ("m", "v"):
        d = p[["partida_id", "temporada", "fim"]].copy()
        for f in feats[:-1]:
            d[f] = p[f"{f}_{lado}"]
        d["casa"] = 1.0 if lado == "m" else 0.0
        d["esc"], d["lado"] = p[f"esc_{lado}"], lado
        linhas.append(d)
    L = pd.concat(linhas, ignore_index=True)
    L["esc_prev"] = np.nan
    r2 = []
    # 2013-2015 (só treino): cada ano previsto com os outros dois, para o modelo de jogo ter a variável nos anos de treino
    for t in (2013, 2014, 2015):
        tr = L.temporada.between(2013, 2015) & (L.temporada != t) & L.esc.notna() & L.fim
        gb = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=300, min_samples_leaf=50,
                                           early_stopping=True, validation_fraction=0.2, random_state=0)
        gb.fit(L.loc[tr, feats], L.loc[tr, "esc"])
        L.loc[L.temporada == t, "esc_prev"] = gb.predict(L.loc[L.temporada == t, feats])
    for t in list(TESTE) + [2026]:
        tr = (L.temporada < t) & L.esc.notna() & L.fim
        te = L.temporada == t
        gb = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=300, min_samples_leaf=50,
                                           early_stopping=True, validation_fraction=0.2, random_state=0)
        gb.fit(L.loc[tr, feats], L.loc[tr, "esc"])
        L.loc[te, "esc_prev"] = gb.predict(L.loc[te, feats])
        ok = te & L.esc.notna()
        if t in TESTE and ok.sum():
            y, yp = L.loc[ok, "esc"], L.loc[ok, "esc_prev"]
            base = L.loc[tr, "esc"].mean()
            r2.append({"temporada": t, "erro médio": (y - yp).abs().mean(), "erro sem modelo": (y - base).abs().mean(),
                       "R²": 1 - ((y - yp) ** 2).sum() / ((y - base) ** 2).sum()})
    r2 = pd.DataFrame(r2)
    for lado in ("m", "v"):
        p[f"prev_{lado}"] = L[L.lado == lado].set_index("partida_id").esc_prev.reindex(p.partida_id).values
    # o que mais derruba a escalação: média do índice por situação (temporadas de teste)
    tt = L[L.temporada.isin(TESTE) & L.esc.notna()]
    sit = pd.DataFrame([
        {"situação": "jogo normal", "índice médio": tt[(tt.prox_importante == 0) & (tt.gap_lider < 0.7)].esc.mean()},
        {"situação": "mata-mata de Libertadores/Copa/Sula em até 10 dias", "índice médio": tt[tt.prox_importante == 1].esc.mean()},
        {"situação": "Libertadores em até 10 dias", "índice médio": tt[tt.prox_libert == 1].esc.mean()},
        {"situação": "3 dias ou menos até outra competição", "índice médio": tt[tt.dias_prox_outra <= 3].esc.mean()},
        {"situação": "sem chance de título nem de G6 nem de cair (reta final)", "índice médio": tt[(tt.gap_g6 > 1) & (tt.folga_z4 > 1)].esc.mean()},
    ])

    # ---------------- 2. modelo de jogo com escalação provável
    def poisson(cols_m, cols_v, nome):
        Xm = np.column_stack([np.ones(len(p))] + cols_m)
        Xv = np.column_stack([np.ones(len(p))] + cols_v)
        P = np.full((len(p), 3), np.nan)
        coefs = None
        for t in list(TESTE) + [2026]:
            tr = (p.temporada < t).values & p.fim.values & ~np.isnan(Xm).any(1) & ~np.isnan(Xv).any(1)
            te = (p.temporada == t).values & ~np.isnan(Xm).any(1) & ~np.isnan(Xv).any(1)
            bm, bv = X.poisson_fit_X(Xm[tr], p.gm.values[tr].astype(float)), X.poisson_fit_X(Xv[tr], p.gv.values[tr].astype(float))
            th = min(np.arange(0, 0.41, 0.02), key=lambda q: E.logloss(X.prever_X(Xm[tr], Xv[tr], bm, bv, q), p.res.values[tr]))
            P[te] = X.prever_X(Xm[te], Xv[te], bm, bv, th)
            coefs = (bm, bv, th)
        return P, coefs

    x = p.x_elo.values
    dm, dv = p.prev_m.values - 10, p.prev_v.values - 10
    am, av = np.nan_to_num(p.esc_m.values - 10), np.nan_to_num(p.esc_v.values - 10)
    fm, fv = p.jogos_14d_m.fillna(2).values - 2, p.jogos_14d_v.fillna(2).values - 2
    P0, _ = poisson([x], [-x], "Elo")
    P1, c1 = poisson([x, dm, dv, fm, fv], [-x, dv, dm, fv, fm], "Elo + escalação provável + desgaste")
    P2, _ = poisson([x, am, av], [-x, av, am], "Elo + escalação real")
    te = p.temporada.isin(TESTE).values & p.fim.values & ~np.isnan(P1).any(1)
    r = p.res.values
    o = pd.read_sql("SELECT partida_id, AvgCH, AvgCD, AvgCA FROM odds", con)
    M = p[["partida_id"]].merge(o, on="partida_id", how="left")[["AvgCH", "AvgCD", "AvgCA"]].values
    M = (1 / M) / (1 / M).sum(1, keepdims=True)
    ok = te & ~np.isnan(M).any(1)
    comp = pd.DataFrame([
        {"modelo": "Elo v2", "quando dá para usar": "a qualquer momento", "log loss": E.logloss(P0[te], r[te])},
        {"modelo": "Elo v2 + escalação provável + desgaste", "quando dá para usar": "dias antes", "log loss": E.logloss(P1[te], r[te])},
        {"modelo": "Elo v2 + escalação real", "quando dá para usar": "~1h antes", "log loss": E.logloss(P2[te], r[te])},
        {"modelo": "mercado (odds de fechamento)", "quando dá para usar": "~na hora", "log loss": E.logloss(M[ok], r[ok])}])

    # ---------------- 3. dificuldade 0-100 e decomposição
    bm, bv, th = c1

    def xpts(xx, a, b, c, d, lado):
        Pm = X.prever_X(np.column_stack([np.ones(len(xx)), xx, a, b, c, d]), np.column_stack([np.ones(len(xx)), -xx, b, a, d, c]), bm, bv, th)
        return 3 * Pm[:, 0] + Pm[:, 1] if lado == "m" else 3 * Pm[:, 2] + Pm[:, 1]

    z = np.zeros(len(p))
    dmn, dvn = np.nan_to_num(dm), np.nan_to_num(dv)
    linhas = []
    for lado, col, rival in (("m", "mandante", "visitante"), ("v", "visitante", "mandante")):
        cheio = xpts(x, dmn, dvn, fm, fv, lado)
        so_elo = xpts(x, z, z, z, z, lado)
        sem_rival_mando = xpts(np.zeros(len(p)), z, z, z, z, lado)
        own, opp = (dmn, dvn) if lado == "m" else (dvn, dmn)
        ownf, oppf = (fm, fv) if lado == "m" else (fv, fm)
        linhas.append(pd.DataFrame({
            "partida_id": p.partida_id, "temporada": p.temporada, "rodada": p.rodada, "data": p.data, "clube": p[col],
            "adversario": p[rival], "em_casa": lado == "m", "encerrado": p.fim,
            "dificuldade": 100 * (1 - cheio / 3),
            "parte_rival_e_mando": 100 * (sem_rival_mando - so_elo) / 3,  # quanto o rival (e jogar fora) tira
            "parte_escalacao": 100 * (so_elo - xpts(x, dmn, dvn, z, z, lado)) / 3,
            "parte_desgaste": 100 * (xpts(x, dmn, dvn, z, z, lado) - cheio) / 3,
            "escalacao_prevista": (p.prev_m if lado == "m" else p.prev_v).values,
            "pontos": np.where(p.fim, np.where((p.gm > p.gv) if lado == "m" else (p.gv > p.gm), 3, np.where(p.gm == p.gv, 1, 0)), np.nan)}))
    D = pd.concat(linhas, ignore_index=True)
    D = D.dropna(subset=["dificuldade"])
    D.round(2).to_sql("dificuldade", con, if_exists="replace", index=False)

    # ---------------- histórias
    s = []
    s.append("## 1. Escalação provável\n\nÍndice de escalação: soma, sobre os titulares, da fatia de minutos que cada um jogou nos 10 jogos anteriores "
             "(11 seria os 11 titulares com todos os minutos dos últimos 10 jogos; a média é perto de 6; mais baixo = rodízio ou desfalques). "
             "O modelo prevê o índice dias antes, só com calendário e tabela.\n\n"
             + sit.round(2).to_markdown(index=False)
             + f"\n\nAcerto do modelo nas temporadas de teste: erro médio de {r2['erro médio'].mean():.2f} pontos de índice, contra "
             f"{r2['erro sem modelo'].mean():.2f} sem modelo (R² médio {r2['R²'].mean():.2f}). Rodízio depende muito de decisões que o calendário "
             "não mostra (lesões, suspensões, escolha do técnico), então a previsão acerta a direção mais do que o tamanho.")
    s.append("## 2. Previsão de jogos com a escalação provável\n\n" + comp.round(4).to_markdown(index=False))

    fut = D[~D.encerrado & (D.temporada == 2026)]
    rest = fut.groupby("clube").agg(jogos=("partida_id", "size"), dificuldade_media=("dificuldade", "mean"),
                                    pontos_esperados=("dificuldade", lambda v: (3 * (1 - v / 100)).sum())).reset_index()
    tab = pd.read_sql("SELECT clube, pontos, posicao FROM classificacao WHERE temporada = 2026", con)
    rest = rest.merge(tab, on="clube").sort_values("posicao")
    s.append("## 3. Quem tem a reta final mais difícil (2026)\n\n`dificuldade média` dos jogos que faltam (0 = vitória certa, 100 = derrota certa).\n\n"
             + rest[["posicao", "clube", "pontos", "jogos", "dificuldade_media", "pontos_esperados"]].round(1).to_markdown(index=False))
    for c in FOCO:
        f = fut[fut.clube == c].sort_values("data")
        if len(f):
            s.append(f"### Jogos que faltam do {c}\n\n" + f.assign(local=np.where(f.em_casa, "casa", "fora"))[
                ["data", "adversario", "local", "dificuldade", "parte_rival_e_mando", "parte_escalacao", "parte_desgaste", "escalacao_prevista"]
            ].round(1).to_markdown(index=False))

    feito = D[D.encerrado & D.temporada.between(2016, 2025)]
    camp = pd.read_sql("SELECT temporada, clube, posicao FROM classificacao WHERE temporada BETWEEN 2016 AND 2025", con)
    tem = feito.groupby(["temporada", "clube"]).agg(dif=("dificuldade", "mean"), pts=("pontos", "sum"),
                                                   esperado=("dificuldade", lambda v: (3 * (1 - v / 100)).sum())).reset_index().merge(camp, on=["temporada", "clube"])
    tem["acima_do_esperado"] = tem.pts - tem.esperado
    corr = tem.dif.corr(tem.pts)
    top = tem.sort_values("acima_do_esperado", ascending=False)
    s.append(f"""## 4. Calendário explica a tabela?

Correlação entre a dificuldade média enfrentada na temporada e os pontos: {corr:.2f}. A dificuldade inclui a força do próprio clube
(o rival é mais "difícil" para um time fraco), então ela é, antes de tudo, um retrato da força de cada um.
Pontos acima do esperado pela dificuldade de cada jogo, 2016–2025:

**Mais acima do esperado:**

{top.head(8)[['temporada', 'clube', 'posicao', 'pts', 'esperado', 'acima_do_esperado']].round(1).to_markdown(index=False)}

**Mais abaixo:**

{top.tail(5).iloc[::-1][['temporada', 'clube', 'posicao', 'pts', 'esperado', 'acima_do_esperado']].round(1).to_markdown(index=False)}""")
    pf = tem[tem.clube.isin(FOCO)].groupby("clube").agg(temporadas=("temporada", "size"), dificuldade_media=("dif", "mean"),
                                                       acima_do_esperado_por_ano=("acima_do_esperado", "mean")).reset_index()
    s.append("### Palmeiras, Flamengo e Corinthians, 2016–2025\n\n" + pf.round(1).to_markdown(index=False))

    (ROOT / "relatorios" / "dificuldade.md").write_text(
        "# Escalação provável e fator de dificuldade\n\nGerado por `scripts/dificuldade.py`. Dificuldade de um jogo para um clube = "
        "100 × (1 − pontos esperados ÷ 3), com o modelo Elo v2 + escalação provável + desgaste. Decomposição, em pontos de dificuldade: "
        "`parte_rival_e_mando` = quanto o rival e o local mudam a dificuldade em relação a um jogo entre iguais (negativo = rival mais fraco); "
        "`parte_escalacao` = efeito das escalações previstas dos dois lados (positivo = o clube deve vir mais fraco que o rival); "
        "`parte_desgaste` = efeito dos jogos nos últimos 14 dias.\n\n" + "\n\n".join(s) + "\n")
    print("\n\n".join(s)[:5000])


if __name__ == "__main__":
    main()
