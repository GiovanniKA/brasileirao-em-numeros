"""Bancada de testes de modelos de previsão (casa/empate/fora), mesma régua para todos.

Régua: parâmetros escolhidos só antes de 2016; teste walk-forward 2016-2025, uma temporada por vez,
com a camada de calibração (Poisson/empates) reajustada só com temporadas anteriores.
Compara com o Elo atual (scripts/elo.py) e com as odds médias de fechamento.

Uso: .venv/bin/python scripts/experimentos.py   -> relatorios/experimentos.md
"""
import itertools
import json
import math
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

import elo as E

ROOT = Path(__file__).resolve().parent.parent
TESTE = range(2016, 2026)


def carregar(con) -> pd.DataFrame:
    j = pd.read_sql("""
        SELECT p.partida_id, p.temporada, p.data, p.mandante, p.visitante,
               p.gols_mandante AS gm, p.gols_visitante AS gv,
               s1.chutes_no_alvo AS sm, s2.chutes_no_alvo AS sv
        FROM partidas p
        LEFT JOIN estat_clube s1 ON s1.partida_id = p.partida_id AND s1.clube = p.mandante
        LEFT JOIN estat_clube s2 ON s2.partida_id = p.partida_id AND s2.clube = p.visitante
        WHERE p.status IS NULL OR p.status = 'finished' ORDER BY p.data, p.partida_id""", con)
    j["res"] = np.select([j.gm > j.gv, j.gm == j.gv], [0, 1], 2)
    return j


# ---------- modelo de ataque/defesa dinâmico (Poisson) -------------------------------------
def ataque_defesa(j, alfa, reg, novo, w=0.0, conv=0.30):
    """Ratings log-escala atk/dfs por clube; log λ_m = μm + atk_m - dfs_v, log λ_v = μv + atk_v - dfs_m.
    Atualiza por gradiente da verossimilhança de Poisson. Sinal = (1-w)*gols + w*conv*chutes_no_alvo
    (quando houver chutes). μm/μv acompanham a média da liga devagar. Devolve λ pré-jogo."""
    atk, dfs, ant = {}, {}, set()
    mu_m, mu_v = math.log(1.45), math.log(1.05)
    lm_out, lv_out = np.empty(len(j)), np.empty(len(j))
    t_atual = None
    for i, (t, m, v, gm, gv, sm, sv) in enumerate(zip(j.temporada, j.mandante, j.visitante, j.gm, j.gv, j.sm, j.sv)):
        if t != t_atual:
            clubes = set(j.mandante[j.temporada == t])
            atk = {c: atk[c] * (1 - reg) if c in ant else novo for c in clubes}
            dfs = {c: dfs[c] * (1 - reg) if c in ant else novo for c in clubes}
            ant, t_atual = clubes, t
        lm = math.exp(mu_m + atk[m] - dfs[v])
        lv = math.exp(mu_v + atk[v] - dfs[m])
        lm_out[i], lv_out[i] = lm, lv
        if w and not (math.isnan(sm) or math.isnan(sv)) and sm + sv > 0:
            ym, yv = (1 - w) * gm + w * conv * sm, (1 - w) * gv + w * conv * sv
        else:
            ym, yv = gm, gv
        em, ev = ym - lm, yv - lv
        atk[m] += alfa * em; dfs[v] -= alfa * em
        atk[v] += alfa * ev; dfs[m] -= alfa * ev
        mu_m += 0.002 * em; mu_v += 0.002 * ev
    return lm_out, lv_out


def calibrar(lm, lv, res, idx_treino):
    """Recalibração fora da amostra: log λ' = a + b·log λ (mandante e visitante) + theta de empates."""
    tr = idx_treino
    pm = E.poisson_fit(np.log(lm[tr]), j_gm[tr])
    pv = E.poisson_fit(np.log(lv[tr]), j_gv[tr])
    def lam(i):
        return np.exp(pm[0] + pm[1] * np.log(lm[i])), np.exp(pv[0] + pv[1] * np.log(lv[i]))
    a, b = lam(tr)
    theta = min(np.arange(0, 0.41, 0.02), key=lambda th: E.logloss(E.prob_1x2(E.matriz_placar(a, b, th)), res[tr]))
    return lambda i: E.prob_1x2(E.matriz_placar(*lam(i), theta))


def walk_forward(j, lm, lv, desde=2006):
    """Probabilidades de teste 2016-2025 a partir de λ crus, recalibrando com temporadas anteriores."""
    P = np.full((len(j), 3), np.nan)
    for t in TESTE:
        tr = np.where((j.temporada >= desde) & (j.temporada < t))[0]
        te = np.where(j.temporada == t)[0]
        P[te] = calibrar(lm, lv, j.res.values, tr)(te)
    return P


def ll_ajuste(j, lm, lv, anos):
    i = np.where(j.temporada.isin(anos))[0]
    f = calibrar(lm, lv, j.res.values, i)
    return E.logloss(f(i), j.res.values[i])


# ---------- força da escalação ------------------------------------------------------------------
def indice_escalacao(con, janela=10) -> pd.DataFrame:
    """Por (partida, clube): soma, sobre os titulares, da fatia de minutos que cada um jogou nos
    `janela` jogos anteriores do clube (titulares de sempre ~ 11; time poupado/desfalcado < 11).
    Só usa jogos anteriores; a escalação é pública ~1h antes do apito, como nas odds de fechamento."""
    e = pd.read_sql("""SELECT e.partida_id, e.clube, e.jogador_id, e.titular, e.minutos, p.data
                       FROM escalacoes_espn e JOIN partidas p USING (partida_id)
                       WHERE p.temporada >= 2012""", con)
    out = []
    for clube, g in e.groupby("clube"):
        jogos = g[["partida_id", "data"]].drop_duplicates().sort_values("data").partida_id.tolist()
        mins = g.pivot_table(index="partida_id", columns="jogador_id", values="minutos", aggfunc="sum").reindex(jogos).fillna(0)
        tit = g[g.titular.astype(bool)].groupby("partida_id").jogador_id.apply(list)
        hist = mins.rolling(janela, min_periods=3).sum().shift(1) / (90 * janela)  # fatia nos jogos anteriores
        n = mins.rolling(janela, min_periods=3).count().iloc[:, 0].shift(1)
        for pid in jogos:
            if pid not in tit or pd.isna(n.get(pid)):
                continue
            h = hist.loc[pid]
            out.append((pid, clube, float(h.reindex(tit[pid]).fillna(0).sum() * janela / max(n[pid], 1))))
    return pd.DataFrame(out, columns=["partida_id", "clube", "idx"])


# Cidade-sede de cada clube (lat, lon), para a distância de viagem do visitante
SEDES = {
    "Belo Horizonte": (-19.92, -43.94, ["America-MG", "Atletico-MG", "Cruzeiro"]),
    "Natal": (-5.79, -35.21, ["America-RN"]), "Curitiba": (-25.43, -49.27, ["Athletico-PR", "Coritiba", "Parana"]),
    "Goiânia": (-16.68, -49.25, ["Atletico-GO", "Goias"]), "Florianópolis": (-27.60, -48.55, ["Avai", "Figueirense"]),
    "Salvador": (-12.97, -38.50, ["Bahia", "Vitoria"]), "Barueri": (-23.51, -46.88, ["Barueri"]),
    "Rio de Janeiro": (-22.91, -43.17, ["Botafogo-RJ", "Flamengo", "Fluminense", "Vasco"]),
    "Bragança Paulista": (-22.95, -46.54, ["Bragantino"]), "Brasília": (-15.83, -48.06, ["Brasiliense"]),
    "Maceió": (-9.67, -35.74, ["CSA"]), "Fortaleza": (-3.73, -38.53, ["Ceara", "Fortaleza"]),
    "Chapecó": (-27.10, -52.62, ["Chapecoense"]), "São Paulo": (-23.55, -46.63, ["Corinthians", "Palmeiras", "Portuguesa", "Sao Paulo"]),
    "Criciúma": (-28.68, -49.37, ["Criciuma"]), "Cuiabá": (-15.60, -56.10, ["Cuiaba"]),
    "Porto Alegre": (-30.03, -51.23, ["Gremio", "Internacional"]), "Presidente Prudente": (-22.12, -51.39, ["Gremio Prudente"]),
    "Campinas": (-22.91, -47.06, ["Guarani", "Ponte Preta"]), "Ipatinga": (-19.47, -42.54, ["Ipatinga"]),
    "Joinville": (-26.30, -48.85, ["Joinville"]), "Caxias do Sul": (-29.17, -51.18, ["Juventude"]),
    "Mirassol": (-20.82, -49.52, ["Mirassol"]), "Recife": (-8.05, -34.88, ["Nautico", "Santa Cruz", "Sport"]),
    "Belém": (-1.46, -48.49, ["Paysandu", "Remo"]), "Santo André": (-23.66, -46.53, ["Santo Andre"]),
    "Santos": (-23.96, -46.33, ["Santos"]), "São Caetano": (-23.62, -46.55, ["Sao Caetano"]),
}
COORD = {c: (la, lo) for la, lo, cs in SEDES.values() for c in cs}
REGIAO = {"N": ["Paysandu", "Remo"], "NE": ["America-RN", "Bahia", "Vitoria", "CSA", "Ceara", "Fortaleza", "Nautico", "Santa Cruz", "Sport"],
          "S": ["Athletico-PR", "Coritiba", "Parana", "Avai", "Figueirense", "Chapecoense", "Criciuma", "Gremio", "Internacional", "Joinville", "Juventude"]}


def distancia_km(a, b):
    (la1, lo1), (la2, lo2) = COORD[a], COORD[b]
    p1, p2, dl = math.radians(la1), math.radians(la2), math.radians(lo2 - lo1)
    return 6371 * math.acos(min(1, math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)))


def calendario(con, j) -> pd.DataFrame:
    """Para mandante e visitante de cada jogo: dias de descanso, jogos nos últimos 14 dias e
    se há jogo de outra competição nos 3 dias seguintes (todas as competições, ESPN)."""
    cl = pd.read_sql("SELECT clube, espn_id FROM clubes", con).astype(str)
    id2 = dict(zip(cl.espn_id, cl.clube))
    o = pd.read_csv(ROOT / "data" / "processed" / "calendario_outras.csv", dtype=str)
    o["data"] = pd.to_datetime(o.data_hora_utc, format="ISO8601", utc=True).dt.tz_localize(None)
    outras = pd.concat([o.assign(clube=o.time1_espn_id.map(id2)), o.assign(clube=o.time2_espn_id.map(id2))]
                       ).dropna(subset=["clube"])[["clube", "data"]].assign(serie_a=False)
    hora = pd.read_sql("SELECT partida_id, data_hora_utc FROM partidas", con)
    s = j[["partida_id", "mandante", "visitante", "data"]].merge(hora, on="partida_id", how="left")
    s["dt"] = pd.to_datetime(s.data_hora_utc, format="ISO8601", utc=True).dt.tz_localize(None)
    s["dt"] = s.dt.fillna(pd.to_datetime(s.data) + pd.Timedelta(hours=21))  # sem hora: fim de tarde em UTC
    serie = pd.concat([s[["mandante", "dt", "partida_id"]].set_axis(["clube", "data", "partida_id"], axis=1),
                       s[["visitante", "dt", "partida_id"]].set_axis(["clube", "data", "partida_id"], axis=1)]).assign(serie_a=True)
    tl = pd.concat([serie, outras]).sort_values(["clube", "data"]).reset_index(drop=True)
    tl["descanso"] = (tl.data - tl.groupby("clube").data.shift()).dt.days.clip(upper=10)
    tl["prox_outra"] = np.nan
    res = []
    for clube, g in tl.groupby("clube"):
        d = g.data.dt.normalize().values  # dias de calendário (não horas)
        outra = g.data[~g.serie_a.astype(bool)].dt.normalize().values
        for i, row in g[g.serie_a.astype(bool)].iterrows():
            t = row.data.normalize()
            n14 = ((d < np.datetime64(t)) & (d >= np.datetime64(t - pd.Timedelta(days=14)))).sum()
            prox = ((outra > np.datetime64(t)) & (outra <= np.datetime64(t + pd.Timedelta(days=3)))).any()
            res.append((row.partida_id, clube, row.descanso, n14, float(prox)))
    out = pd.DataFrame(res, columns=["partida_id", "clube", "descanso", "jogos_14d", "outra_em_3d"])
    return out.drop_duplicates(["partida_id", "clube"])


def nada_em_jogo(j: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Com a tabela de antes de cada jogo (temporadas de 38 rodadas, a partir da 25ª rodada), marca o clube
    que já não alcança o 6º lugar nem pode cair para o Z4 com os pontos que ainda restam."""
    fm, fv = np.zeros(len(j)), np.zeros(len(j))
    for t, g in j[j.temporada >= 2006].groupby("temporada"):
        pts, jogos = {}, {}
        for i, m, v, gm, gv in zip(g.index, g.mandante, g.visitante, g.gm, g.gv):
            if jogos.get(m, 0) >= 24 and len(pts) == 20:
                tab = sorted(pts.values(), reverse=True)
                sexto, z4 = tab[5], tab[16]
                for c, f in [(m, fm), (v, fv)]:
                    rest = 3 * (38 - jogos.get(c, 0))
                    p = pts.get(c, 0)
                    f[i] = float(p + rest < sexto and p - z4 > rest)
            for c, ganho in [(m, 3 if gm > gv else 1 if gm == gv else 0), (v, 3 if gv > gm else 1 if gm == gv else 0)]:
                pts[c] = pts.get(c, 0) + ganho
                jogos[c] = jogos.get(c, 0) + 1
    return fm, fv


def modelo_X(j, extras_m, extras_v, desde=2013):
    """Poisson com [1, Elo, extras...] para gols do mandante e do visitante; walk-forward 2016-2025."""
    Xm = np.column_stack([np.ones(len(j)), j_x] + extras_m)
    Xv = np.column_stack([np.ones(len(j)), -j_x] + extras_v)
    P = np.full((len(j), 3), np.nan)
    for t in TESTE:
        tr = np.where((j.temporada >= desde) & (j.temporada < t))[0]
        te = np.where(j.temporada == t)[0]
        bm, bv = poisson_fit_X(Xm[tr], j_gm[tr]), poisson_fit_X(Xv[tr], j_gv[tr])
        th = min(np.arange(0, 0.41, 0.02), key=lambda th: E.logloss(prever_X(Xm[tr], Xv[tr], bm, bv, th), j.res.values[tr]))
        P[te] = prever_X(Xm[te], Xv[te], bm, bv, th)
    return P, bm, bv


def poisson_fit_X(X, y):
    beta = np.zeros(X.shape[1]); beta[0] = math.log(y.mean())
    for _ in range(50):
        mu = np.exp(X @ beta)
        beta = beta + np.linalg.solve(X.T @ (X * mu[:, None]), X.T @ (y - mu))
    return beta


def prever_X(Xm, Xv, bm, bv, theta):
    return E.prob_1x2(E.matriz_placar(np.exp(Xm @ bm), np.exp(Xv @ bv), theta))


# ---------- avaliação ------------------------------------------------------------------------
def placar(j, P, odds):
    te = j.temporada.isin(TESTE).values
    r = j.res.values
    linhas = {}
    for nome, X in P.items():
        linhas[nome] = {"log loss": E.logloss(X[te], r[te]), "RPS": E.rps(X[te], r[te]),
                        "por temporada vence o Elo": sum(E.logloss(X[(j.temporada == t).values], r[(j.temporada == t).values])
                                                         < E.logloss(P["Elo atual"][(j.temporada == t).values], r[(j.temporada == t).values])
                                                         for t in TESTE)}
    ok = te & ~np.isnan(odds).any(1)
    linhas["Mercado (odds)"] = {"log loss": E.logloss(odds[ok], r[ok]), "RPS": E.rps(odds[ok], r[ok]),
                                "por temporada vence o Elo": None}
    return pd.DataFrame(linhas).T


def main():
    global j_gm, j_gv
    con = sqlite3.connect(E.DB)
    j = carregar(con)
    j_gm, j_gv = j.gm.values.astype(float), j.gv.values.astype(float)
    log = []

    # Elo atual (mesmos parâmetros do modelo publicado), com a mesma recalibração walk-forward
    m = json.loads((ROOT / "data" / "processed" / "modelo.json").read_text())
    pm, pv, _ = E.rodar_elo(j, m["K"], m["mando"], m["regressao"], m["entrante"])
    x = (pm - pv) / 400
    P = {"Elo atual": np.full((len(j), 3), np.nan)}
    for t in TESTE:
        tr = (j.temporada >= 2006) & (j.temporada < t)
        te = (j.temporada == t).values
        p = E.ajustar_placar(x[tr.values], j_gm[tr.values], j_gv[tr.values], j.res.values[tr.values])
        P["Elo atual"][te] = E.prever(x[te], p)

    # 1. ataque/defesa por gols: parâmetros em 2006-2015
    grade = list(itertools.product([0.01, 0.02, 0.03, 0.05, 0.08], [0, 0.2, 0.4], [-0.15, -0.08, 0]))
    res1 = sorted((ll_ajuste(j, *ataque_defesa(j, a, r, n), range(2006, 2016)), a, r, n) for a, r, n in grade)
    ll, a1, r1, n1 = res1[0]
    log.append(f"Ataque/defesa por gols: melhor em 2006–2015 alfa={a1}, regressão={r1}, entrante={n1} (log loss de ajuste {ll:.4f}). "
               f"Vizinhos: {[(round(x[0], 4), x[1], x[2], x[3]) for x in res1[1:4]]}")
    lm1, lv1 = ataque_defesa(j, a1, r1, n1)
    P["Ataque/defesa (gols)"] = walk_forward(j, lm1, lv1)

    # 2. mistura com chutes no alvo: w escolhido em 2011-2015 (chutes existem desde 2010)
    res2 = sorted((ll_ajuste(j, *ataque_defesa(j, a1, r1, n1, w), range(2011, 2016)), w) for w in [0, 0.25, 0.5, 0.75, 1.0])
    ll2, w2 = res2[0]
    log.append(f"Chutes no alvo: log loss de ajuste 2011–2015 por peso w: {[(w, round(l, 4)) for l, w in sorted(res2, key=lambda x: x[1])]}; escolhido w={w2}")
    lm2, lv2 = ataque_defesa(j, a1, r1, n1, w2)
    P[f"Ataque/defesa (gols + chutes, w={w2})"] = walk_forward(j, lm2, lv2)

    # 3. combinação: média das probabilidades com peso escolhido em 2014-2015 (ainda fora do teste)
    melhor_ad = P[f"Ataque/defesa (gols + chutes, w={w2})"]
    ajuste = np.where(j.temporada.isin([2014, 2015]))[0]
    pe_aj = walk_forward_ate(j, x, lm2, lv2, ajuste)
    res3 = sorted((E.logloss(c * pe_aj[0] + (1 - c) * pe_aj[1], j.res.values[ajuste]), c) for c in np.arange(0, 1.01, 0.1))
    c3 = round(float(res3[0][1]), 1)
    log.append(f"Combinação: peso do Elo escolhido em 2014–2015 = {c3}")
    P[f"Combinação ({c3:.0%} Elo)"] = c3 * P["Elo atual"] + (1 - c3) * melhor_ad

    # 4. Elo + força da escalação (índice de titulares regulares), coeficientes só com temporadas anteriores
    idx = indice_escalacao(con)
    jm = j[["partida_id", "mandante"]].merge(idx, left_on=["partida_id", "mandante"], right_on=["partida_id", "clube"], how="left").idx.values
    jv = j[["partida_id", "visitante"]].merge(idx, left_on=["partida_id", "visitante"], right_on=["partida_id", "clube"], how="left").idx.values
    tem = ~np.isnan(jm) & ~np.isnan(jv)
    dm, dv = np.nan_to_num(jm - 10), np.nan_to_num(jv - 10)  # centrado perto do típico; ausente = 0
    Xm = np.column_stack([np.ones(len(j)), x, dm, dv])
    Xv = np.column_stack([np.ones(len(j)), -x, dv, dm])
    P4 = np.full((len(j), 3), np.nan)
    coefs = []
    for t in TESTE:
        tr = np.where((j.temporada >= 2013) & (j.temporada < t) & tem)[0]
        te = np.where(j.temporada == t)[0]
        bm, bv = poisson_fit_X(Xm[tr], j_gm[tr]), poisson_fit_X(Xv[tr], j_gv[tr])
        th = min(np.arange(0, 0.41, 0.02), key=lambda th: E.logloss(prever_X(Xm[tr], Xv[tr], bm, bv, th), j.res.values[tr]))
        P4[te] = prever_X(Xm[te], Xv[te], bm, bv, th)
        coefs.append((t, np.round(bm, 3).tolist()))
    log.append(f"Escalação: índice disponível em {tem[j.temporada.isin(TESTE).values].mean():.0%} dos jogos de teste; "
               f"coeficientes do mandante [intercepto, Elo, índice próprio, índice rival] em 2016 e 2025: {coefs[0][1]}, {coefs[-1][1]}")
    P["Elo + escalação"] = P4

    # 5. circunstâncias: distância de viagem do visitante e região do mandante (estudos do Brasileirão 2003-07)
    global j_x
    j_x = x
    dist = np.array([distancia_km(m, v) / 1000 for m, v in zip(j.mandante, j.visitante)])  # milhares de km
    reg = {r: np.array([m in cs for m in j.mandante], float) for r, cs in REGIAO.items()}
    esc_m, esc_v = [dm, dv], [dv, dm]
    P5, bm5, bv5 = modelo_X(j, esc_m + [dist], esc_v + [dist])
    log.append(f"Distância: coeficiente (por 1.000 km) nos gols do mandante {bm5[-1]:+.3f}, do visitante {bv5[-1]:+.3f}")
    P["Elo + escalação + distância"] = P5
    nne = reg["N"] + reg["NE"]  # Norte quase não aparece (só Remo em 2026): junto ao Nordeste
    P6, bm6, bv6 = modelo_X(j, esc_m + [dist, nne, reg["S"]], esc_v + [dist, nne, reg["S"]])
    log.append(f"Região do mandante (N/NE, S vs. Sudeste/Centro-Oeste), gols do mandante: {np.round(bm6[-2:], 3).tolist()}, "
               f"do visitante: {np.round(bv6[-2:], 3).tolist()}")
    P["Elo + escalação + distância + região"] = P6

    # 6. calendário: descanso, sequência de jogos e jogo de outra competição logo depois
    cal = calendario(con, j)
    def lado(col_clube, col):
        return j[["partida_id", col_clube]].merge(cal, left_on=["partida_id", col_clube], right_on=["partida_id", "clube"],
                                                  how="left")[col].values
    dm_ = np.nan_to_num(lado("mandante", "descanso"), nan=7) - 7
    dv_ = np.nan_to_num(lado("visitante", "descanso"), nan=7) - 7
    nm_, nv_ = np.nan_to_num(lado("mandante", "jogos_14d"), nan=3) - 3, np.nan_to_num(lado("visitante", "jogos_14d"), nan=3) - 3
    om_, ov_ = np.nan_to_num(lado("mandante", "outra_em_3d")), np.nan_to_num(lado("visitante", "outra_em_3d"))
    P7, bm7, bv7 = modelo_X(j, esc_m + [dm_, dv_, nm_, nv_, om_, ov_], esc_v + [dv_, dm_, nv_, nm_, ov_, om_])
    log.append("Calendário, gols do mandante [descanso próprio, descanso rival, jogos 14d próprio, rival, outra em 3d próprio, rival]: "
               f"{np.round(bm7[-6:], 3).tolist()}; com outra competição em 3 dias: {om_[j.temporada.isin(TESTE).values].mean():.0%} dos mandantes")
    P["Elo + escalação + calendário"] = P7

    # 7. peso do jogo na reta final: clube sem nada em jogo
    fm, fv = nada_em_jogo(j)
    P8, bm8, bv8 = modelo_X(j, esc_m + [fm, fv], esc_v + [fv, fm])
    te_ = j.temporada.isin(TESTE).values
    log.append(f"Sem nada em jogo: {fm[te_].mean():.1%} dos mandantes e {fv[te_].mean():.1%} dos visitantes no teste; "
               f"gols do mandante [próprio, rival]: {np.round(bm8[-2:], 3).tolist()}, do visitante: {np.round(bv8[-2:], 3).tolist()}")
    P["Elo + escalação + nada em jogo"] = P8

    odds =pd.read_sql("SELECT partida_id, AvgCH, AvgCD, AvgCA FROM odds", con)
    o = j[["partida_id"]].merge(odds, on="partida_id", how="left")[["AvgCH", "AvgCD", "AvgCA"]].values
    O = (1 / o) / (1 / o).sum(1, keepdims=True)

    tab = placar(j, P, O)
    print("\n".join(log)); print(tab.round(4).to_string())
    escrever(tab, log, {"alfa": a1, "regressao": r1, "entrante": n1, "w": w2, "peso_elo": c3})
    return tab


def walk_forward_ate(j, x, lm, lv, idx):
    """Probabilidades do Elo e do ataque/defesa para as linhas idx, ajustadas só com temporadas anteriores."""
    t0 = j.temporada.values[idx].min()
    tr = np.where((j.temporada >= 2006) & (j.temporada < t0))[0]
    p = E.ajustar_placar(x[tr], j_gm[tr], j_gv[tr], j.res.values[tr])
    return E.prever(x[idx], p), calibrar(lm, lv, j.res.values, tr)(idx)


def escrever(tab, log, params):
    t = tab.copy()
    t["log loss"] = t["log loss"].map(lambda v: f"{v:.4f}")
    t["RPS"] = t["RPS"].map(lambda v: f"{v:.4f}")
    t["por temporada vence o Elo"] = t["por temporada vence o Elo"].map(lambda v: "–" if v is None or pd.isna(v) else f"{int(v)}/10")
    (ROOT / "relatorios" / "experimentos.md").write_text(f"""# Experimentos de modelo

Gerado por `scripts/experimentos.py`. Teste: 2016–2025, walk-forward (cada temporada prevista só com o passado). Menor é melhor.

{t.to_markdown()}

## Log

""" + "\n".join(f"- {l}" for l in log) + f"\n\nParâmetros escolhidos: `{json.dumps(params)}`\n" + PESQUISA)


PESQUISA = """
## Conclusão

- Só a **força da escalação** melhora o Elo de forma consistente (7/10 temporadas). Ela usa os titulares, públicos ~1h antes do jogo, como as odds de fechamento; serve para previsão pré-jogo, não para simular rodadas futuras (lá a escalação é desconhecida).
- Distância de viagem, região, calendário (com Copa do Brasil, Libertadores e Sul-Americana), ataque/defesa por gols, chutes no alvo e "nada em jogo" não melhoram o teste. Os resultados negativos ficam registrados acima.
- A distância até o mercado (~0,02 de log loss) se concentra nos jogos em que o Elo e as odds discordam mais de 10 pontos percentuais, e não no início da temporada nem nos jogos de promovidos.

## O que a literatura considera (pesquisa de 17/11/2026)

| Fator | Evidência | Resultado aqui |
|---|---|---|
| Distância de viagem | Um dos maiores efeitos em 61 mil jogos europeus ([Settembre et al., JSA 2024](https://sage.cnpereading.com/doi/10.3233/JSA-240745)); no Brasileirão 2003–07 a distância do visitante pesava e o mando era maior no N/NE/S ([RBF](https://rbf.ufv.br/index.php/RBFutebol/article/view/6)) | Efeito ~0 em 2013–2025 |
| Mando em queda | Brasileirão 2003–2023, queda contínua; menor sem público em 2020 ([Journal of Human Kinetics 2022](https://doi.org/10.2478/hukin-2022-0047)) | Mando medido nos dados (Elo) |
| Descanso, sequência, rodízio, tempo do técnico | Efeitos menores no mesmo estudo europeu | Rodízio ajuda; descanso não |
| Valor de mercado do elenco | ~ tão bom quanto as odds em seleções ([Peeters 2018](https://thesis.eur.nl/pub/34476/MA-Thesis-Frank-Peschier-359484.pdf)), mas não supera o Elo em clubes ([arXiv 2411.09085](https://arxiv.org/html/2411.09085v1)) | Não testado: o dump do Transfermarkt cobre pouco antes de 2020 |
| Pi-ratings, Dixon-Coles com peso no tempo, XGBoost sobre ratings | Melhores modelos do Soccer Prediction Challenge 2017 (RPS ~0,205–0,208) ([Berrar et al.](https://link.springer.com/article/10.1007/s10994-018-5763-8); [penaltyblog](https://penaltyblog.readthedocs.io/en/latest/models/overview.html)) | Ataque/defesa dinâmico ≈ Elo; nosso RPS 0,207 |
| Altitude | +1,1 p.p. de vitória do mandante por 100 m de diferença (Europa) | Irrelevante na Série A |
"""


if __name__ == "__main__":
    main()
