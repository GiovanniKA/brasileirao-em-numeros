"""Elo único para Série A e Série B (+ confrontos entre clubes A/B nas copas), testado nos jogos da Série A.

Ideia: o promovido chega à Série A com a força que mostrou na B, em vez do valor fixo do Elo atual.
- Série B a partir de 2008 (o que a ESPN tem). Até lá, os clubes da B entram com `inicio_b`.
- Entre temporadas, cada clube regride para a média da divisão em que vai jogar.
- Jogos de copa só entram quando os dois clubes estão na A ou na B naquele ano.
Régua: a mesma de experimentos_elo.py (camada de placar walk-forward, teste 2016-2025 só na Série A).

Uso: .venv/bin/python scripts/elo_ab.py   -> relatorios/elo_ab.md
"""
import itertools
import json
import math
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

import elo as E
import experimentos_elo as X
from enriquecer import clube_espn

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"


def jogos_todos(con):
    """Série A (banco) + Série B e copas (ESPN), com a divisão de cada clube em cada temporada."""
    a = X.carregar(con).assign(competicao="Série A")
    o = pd.read_parquet(PROC / "outras_partidas.parquet")
    o = o[o.encerrado.fillna(False).astype(bool)].dropna(subset=["mandante_gols", "visitante_gols"])
    o["mandante"] = [clube_espn(n, t) for n, t in zip(o.mandante_nome, o.temporada)]
    o["visitante"] = [clube_espn(n, t) for n, t in zip(o.visitante_nome, o.temporada)]
    o["data"] = o.data_hora_utc.str[:10]
    o = o.rename(columns={"mandante_gols": "gm", "visitante_gols": "gv"})
    divisao = {}
    for t, g in a.groupby("temporada"):
        for c in set(g.mandante) | set(g.visitante):
            divisao[(t, c)] = "A"
    for t, g in o[o.competicao == "Série B"].groupby("temporada"):
        for c in set(g.mandante) | set(g.visitante):
            divisao.setdefault((t, c), "B")
    b = o[o.competicao == "Série B"]
    copa = o[(o.competicao != "Série B")]
    copa = copa[[((t, m) in divisao) and ((t, v) in divisao) for t, m, v in zip(copa.temporada, copa.mandante, copa.visitante)]]
    cols = ["temporada", "data", "mandante", "visitante", "gm", "gv", "competicao"]
    j = pd.concat([a[cols + ["partida_id", "res", "m_casa", "m_empate", "m_fora"]], b[cols], copa[cols]], ignore_index=True)
    j = j.sort_values(["data", "competicao"]).reset_index(drop=True)
    j[["gm", "gv"]] = j[["gm", "gv"]].astype(int)
    return j, divisao


def elo_ab(j, divisao, K, H, reg, inicio_b, novo_b, usar_copas=True):
    """Elo pré-jogo para todos os jogos. Clube novo na B entra em `novo_b` abaixo da média da B."""
    R, t_atual = {}, None
    pm, pv = np.full(len(j), np.nan), np.full(len(j), np.nan)
    for i, (t, m, v, gm, gv, comp) in enumerate(zip(j.temporada, j.mandante, j.visitante, j.gm, j.gv, j.competicao)):
        if comp not in ("Série A", "Série B") and not usar_copas:
            continue
        if t != t_atual:
            div = {c: d for (tt, c), d in divisao.items() if tt == t}
            media = {d: np.mean([R[c] for c, dd in div.items() if dd == d and c in R]) if any(dd == d and c in R for c, dd in div.items())
                     else (1500 if d == "A" else 1500 + inicio_b) for d in ("A", "B")}
            for c, d in div.items():
                if c in R:
                    R[c] = media[d] + (R[c] - media[d]) * (1 - reg)
                else:
                    R[c] = (1500 if d == "A" else 1500 + inicio_b) if t_atual is None or (d == "B" and t <= 2008) \
                        else media[d] + (novo_b if d == "B" else -30)
            t_atual = t
        R.setdefault(m, 1500 + inicio_b); R.setdefault(v, 1500 + inicio_b)
        rm, rv = R[m], R[v]
        pm[i], pv[i] = rm, rv
        e = 1 / (1 + 10 ** (-(rm + H - rv) / 400))
        s = 1.0 if gm > gv else 0.5 if gm == gv else 0.0
        d = K * E.mult_margem(abs(gm - gv)) * (s - e)
        R[m], R[v] = rm + d, rv - d
    return pm, pv


def main():
    con = sqlite3.connect(E.DB)
    j, divisao = jogos_todos(con)
    base = json.loads((PROC / "modelo.json").read_text())
    K, H, reg = base["K"], base["mando"], base["regressao"]
    a = j[j.competicao == "Série A"].reset_index(drop=True)
    ia = np.where(j.competicao == "Série A")[0]
    print(j.competicao.value_counts().to_dict())

    def ll(pm, pv, anos):
        return X.avaliar(a, pm[ia], pv[ia], anos)

    # referência: Elo atual nos mesmos jogos
    pm0, pv0 = E.rodar_elo(a, K, H, reg, base["entrante"])
    ref_aj, _ = X.avaliar(a, pm0, pv0, X.AJUSTE)
    ref_te, P0 = X.avaliar(a, pm0, pv0, X.TESTE)

    grade = list(itertools.product([-150, -100, -60], [-60, -30, 0], [True, False]))
    res = sorted((ll(*elo_ab(j, divisao, K, H, reg, ib, nb, uc), X.AJUSTE)[0], ib, nb, uc) for ib, nb, uc in grade)
    _, ib, nb, uc = res[0]
    pm, pv = elo_ab(j, divisao, K, H, reg, ib, nb, uc)
    te, P1 = ll(pm, pv, X.TESTE)

    # onde muda: jogos da Série A com clube que veio da B
    veio_b = np.array([divisao.get((t - 1, m)) == "B" or divisao.get((t - 1, v)) == "B"
                       for t, m, v in zip(a.temporada, a.mandante, a.visitante)])
    tt = a.temporada.isin(X.TESTE).values
    r = a.res.values
    def sub(P, m):
        return E.logloss(P[m], r[m])
    linhas = [
        {"modelo": "Elo atual", "ajuste 2012–15": ref_aj, "teste 2016–25": ref_te,
         "jogos com promovido": sub(P0, tt & veio_b), "demais jogos": sub(P0, tt & ~veio_b)},
        {"modelo": f"Elo A+B (B começa {ib:+}, novo na B {nb:+}, copas {'sim' if uc else 'não'})", "ajuste 2012–15": res[0][0],
         "teste 2016–25": te, "jogos com promovido": sub(P1, tt & veio_b), "demais jogos": sub(P1, tt & ~veio_b)},
    ]
    tab = pd.DataFrame(linhas)
    vence = sum(E.logloss(P1[(a.temporada == t).values], r[(a.temporada == t).values])
                < E.logloss(P0[(a.temporada == t).values], r[(a.temporada == t).values]) for t in X.TESTE)
    print(tab.round(4).to_string(index=False), f"\nvence o Elo atual em {vence}/10 temporadas; jogos com promovido no teste: {(tt & veio_b).sum()}")
    (ROOT / "relatorios" / "elo_ab.md").write_text(
        "# Elo com Série A e Série B\n\nGerado por `scripts/elo_ab.py`. Log loss (menor é melhor) nos jogos da Série A; "
        "camada de placar ajustada só com temporadas anteriores.\n\n" + tab.round(4).to_markdown(index=False)
        + f"\n\nO Elo A+B vence o atual em {vence} de 10 temporadas de teste. Jogos de teste com clube vindo da Série B: {(tt & veio_b).sum()}.\n\n"
        + "Grade de ajuste (2012–2015): " + ", ".join(f"({x[1]}, {x[2]}, {'copas' if x[3] else 'sem copas'}): {x[0]:.4f}" for x in res[:6]) + "\n")


if __name__ == "__main__":
    main()
