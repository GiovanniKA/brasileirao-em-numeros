"""Variações do Elo, mesma régua de experimentos.py (teste walk-forward 2016-2025).

1. K maior no início da temporada (o rating sabe menos quando os elencos acabaram de mudar)
2. Mando que varia por temporada (medido nas 2 temporadas anteriores)
3. Atualização puxada pelas odds de fechamento dos jogos já disputados (2012+)
Parâmetros novos escolhidos só em 2012-2015; o resto vem do Elo publicado.

Uso: .venv/bin/python scripts/experimentos_elo.py  -> relatorios/experimentos_elo.md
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
AJUSTE = range(2012, 2016)


def carregar(con):
    j = E.carregar(con)
    j["res"] = np.select([j.gm > j.gv, j.gm == j.gv], [0, 1], 2)
    o = pd.read_sql("SELECT partida_id, AvgCH, AvgCD, AvgCA FROM odds", con)
    j = j.merge(o, on="partida_id", how="left")
    imp = 1 / j[["AvgCH", "AvgCD", "AvgCA"]].values
    M = imp / imp.sum(1, keepdims=True)
    j["e_mkt"] = M[:, 0] + 0.5 * M[:, 1]  # pontos esperados do mandante (1/0,5/0) segundo o mercado
    j[["m_casa", "m_empate", "m_fora"]] = M
    return j


def mando_por_temporada(j, H_fixo):
    """Mando de cada temporada medido nas 2 anteriores (aproveitamento do mandante em Elo)."""
    H = {}
    for t in sorted(j.temporada.unique()):
        r = j.res[j.temporada.isin([t - 1, t - 2])]
        if len(r) < 300:
            H[t] = H_fixo
            continue
        e = (1 - r / 2).mean()
        H[t] = 400 * math.log10(e / (1 - e))
    return H


def elo_v(j, K, H, reg, novo, boost=0.0, n_boost=0, w_mkt=0.0):
    """Elo com variações. H pode ser número ou dict por temporada."""
    R, ant, jogos = {}, set(), {}
    pm, pv = np.empty(len(j)), np.empty(len(j))
    t_atual = None
    for i, (t, m, v, gm, gv, em) in enumerate(zip(j.temporada, j.mandante, j.visitante, j.gm, j.gv, j.e_mkt)):
        if t != t_atual:
            clubes = set(j.mandante[j.temporada == t])
            R = {c: (1500 + (R[c] - 1500) * (1 - reg)) if c in ant and c in R else 1500 + novo for c in clubes} \
                if t_atual else {c: 1500.0 for c in clubes}
            ant, t_atual, jogos = clubes, t, {}
        h = H[t] if isinstance(H, dict) else H
        rm, rv = R[m], R[v]
        pm[i], pv[i] = rm, rv
        e = 1 / (1 + 10 ** (-(rm + h - rv) / 400))
        s = 1.0 if gm > gv else 0.5 if gm == gv else 0.0
        if w_mkt and not math.isnan(em):
            s = (1 - w_mkt) * s + w_mkt * em
            mult = (1 - w_mkt) * E.mult_margem(abs(gm - gv)) + w_mkt
        else:
            mult = E.mult_margem(abs(gm - gv))
        k = K * (1 + boost * (jogos.get(m, 0) < n_boost)), K * (1 + boost * (jogos.get(v, 0) < n_boost))
        d = mult * (s - e)
        R[m], R[v] = rm + k[0] * d, rv - k[1] * d
        jogos[m], jogos[v] = jogos.get(m, 0) + 1, jogos.get(v, 0) + 1
    return pm, pv


def avaliar(j, pm, pv, anos):
    """Probabilidades walk-forward (camada de placar com temporadas anteriores) e log loss nos anos dados."""
    x = (pm - pv) / 400
    P = np.full((len(j), 3), np.nan)
    for t in anos:
        tr = ((j.temporada >= 2006) & (j.temporada < t)).values
        te = (j.temporada == t).values
        p = E.ajustar_placar(x[tr], j.gm.values[tr], j.gv.values[tr], j.res.values[tr])
        P[te] = E.prever(x[te], p)
    m = j.temporada.isin(anos).values
    return E.logloss(P[m], j.res.values[m]), P


def main():
    con = sqlite3.connect(E.DB)
    j = carregar(con)
    base = json.loads((ROOT / "data" / "processed" / "modelo.json").read_text())
    K, H, reg, novo = base["K"], base["mando"], base["regressao"], base["entrante"]
    log, P = [], {}

    def ll_aj(**kw):
        return avaliar(j, *elo_v(j, **kw), AJUSTE)[0]

    padrao = dict(K=K, H=H, reg=reg, novo=novo)
    ll0 = ll_aj(**padrao)
    _, P["Elo atual"] = avaliar(j, *elo_v(j, **padrao), TESTE)

    # 1. K maior no início
    g1 = sorted((ll_aj(**padrao, boost=b, n_boost=n), b, n) for b, n in itertools.product([0.5, 1, 2, 3], [5, 10, 15]))
    _, b1, n1 = g1[0]
    log.append(f"K inicial: melhor em 2012–2015 boost={b1} nos primeiros {n1} jogos (log loss {g1[0][0]:.4f} contra {ll0:.4f} sem)")
    _, P[f"K ×{1 + b1:g} nos {n1} primeiros jogos"] = avaliar(j, *elo_v(j, **padrao, boost=b1, n_boost=n1), TESTE)

    # 2. mando por temporada
    Ht = mando_por_temporada(j, H)
    log.append("Mando medido nas 2 temporadas anteriores: " + ", ".join(f"{t}: {Ht[t]:.0f}" for t in range(2012, 2027, 2)))
    _, P["Mando variável"] = avaliar(j, *elo_v(j, K=K, H=Ht, reg=reg, novo=novo), TESTE)

    # 3. odds na atualização
    g3 = sorted((ll_aj(**padrao, w_mkt=w), w) for w in [0.25, 0.5, 0.75, 1.0])
    _, w3 = g3[0]
    # com a odds o rating pode precisar de outro K
    g3k = sorted((ll_aj(K=k, H=H, reg=reg, novo=novo, w_mkt=w3), k) for k in [4, 6, 8, 12, 16, 24])
    _, k3 = g3k[0]
    log.append(f"Odds na atualização: por peso {[(w, round(l, 4)) for l, w in sorted(g3, key=lambda x: x[1])]}; escolhido w={w3}, K={k3}")
    _, P[f"Odds na atualização (w={w3}, K={k3})"] = avaliar(j, *elo_v(j, K=k3, H=H, reg=reg, novo=novo, w_mkt=w3), TESTE)

    # 4. tudo junto
    _, P["Tudo junto"] = avaliar(j, *elo_v(j, K=k3, H=Ht, reg=reg, novo=novo, boost=b1, n_boost=n1, w_mkt=w3), TESTE)

    te = j.temporada.isin(TESTE).values
    r = j.res.values
    tab = []
    for nome, X in P.items():
        tab.append({"modelo": nome, "log loss": E.logloss(X[te], r[te]), "RPS": E.rps(X[te], r[te]),
                    "vence o Elo atual": sum(E.logloss(X[(j.temporada == t).values], r[(j.temporada == t).values])
                                             < E.logloss(P["Elo atual"][(j.temporada == t).values], r[(j.temporada == t).values]) for t in TESTE)})
    M = j[["m_casa", "m_empate", "m_fora"]].values
    ok = te & ~np.isnan(M).any(1)
    tab.append({"modelo": "Mercado (odds)", "log loss": E.logloss(M[ok], r[ok]), "RPS": E.rps(M[ok], r[ok]), "vence o Elo atual": None})
    tab = pd.DataFrame(tab)
    print("\n".join(log)); print(tab.round(4).to_string(index=False))
    (ROOT / "relatorios" / "experimentos_elo.md").write_text(
        "# Variações do Elo\n\nGerado por `scripts/experimentos_elo.py`. Teste walk-forward 2016–2025; parâmetros novos escolhidos em 2012–2015.\n\n"
        + tab.assign(**{"log loss": tab["log loss"].round(4), "RPS": tab["RPS"].round(4)}).to_markdown(index=False)
        + "\n\n## Log\n\n" + "\n".join(f"- {l}" for l in log) + "\n")
    json.dump({"boost": b1, "n_boost": n1, "w_mkt": w3, "K_mkt": k3},
              open(ROOT / "data" / "processed" / "elo_variacoes.json", "w"))


if __name__ == "__main__":
    main()
