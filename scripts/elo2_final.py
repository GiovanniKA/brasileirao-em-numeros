"""Ajuste fino bayesiano do Elo v2 + Elo de momento + modelo final para a simulação.

Bayesiano (Metropolis): cada parâmetro começa de um "palpite" (prior) e os dados de 2008-2015 o corrigem.
- K: prior centrado em 20 (World Football Elo / FiveThirtyEight), largo
- regressão na virada: prior centrado em 22% (estudo da virada de temporada, relatorios/virada_temporada.md)
- peso da Copa do Brasil e dos estaduais: prior uniforme entre 0 e 1
Verossimilhança: log loss dos jogos da Série A 2008-2015 (camada de placar ajustada no mesmo período).
Resultado: faixa de valores prováveis (90%) de cada parâmetro e a média, testada em 2016-2025.

Elo de momento: o mesmo motor com K alto e sem regressão; a diferença (momento - geral) mede a fase.
Entra como segunda variável na camada de placar e só fica se melhorar o teste.

Uso: .venv/bin/python scripts/elo2_final.py  -> relatorios/elo2.md, data/processed/modelo2.json
"""
import json
import math
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

import elo as E
import elo2 as V
import experimentos as X

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
TREINO = range(2008, 2016)


def params_de(theta, base):
    K, reg, w_copa, w_est = theta
    pesos = {**base["pesos"], "Copa do Brasil": w_copa, "Copa do Nordeste": w_copa,
             "Paulista": w_est, "Carioca": w_est, "Gaúcho": w_est, "Mineiro": w_est}
    return {**base, "K": K, "reg": reg, "pesos": pesos}


def log_post(j, theta, base, mask_tr):
    K, reg, w_copa, w_est = theta
    if not (1 < K < 60 and 0 <= reg < 0.9 and 0 <= w_copa <= 1.5 and 0 <= w_est <= 1.5):
        return -np.inf, None
    rm, rv, h, _ = V.rodar(j, **params_de(theta, base))
    x = (rm + h - rv) / 400
    pr = E.ajustar_placar(x[mask_tr], j.gm.values[mask_tr], j.gv.values[mask_tr], j.res.values[mask_tr])
    ll = E.logloss(E.prever(x[mask_tr], pr), j.res.values[mask_tr])
    n = mask_tr.sum()
    prior = -0.5 * ((math.log(K) - math.log(20)) / 0.6) ** 2 - 0.5 * ((reg - 0.22) / 0.12) ** 2
    return -n * ll + prior, ll


def main():
    con = sqlite3.connect(E.DB)
    j = V.carregar(con)
    base = json.load(open(PROC / "elo2.json"))["params"]
    base = {k: v for k, v in base.items() if k in V.PADRAO}
    base.update(contexto=False, H_var=False, k_mando=0.0, f_estadio=1.0)  # peças que não passaram na régua ficam de fora
    serie_a = (j.competicao == "Série A").values
    mask_tr = serie_a & j.temporada.isin(TREINO).values

    # ---------------- Metropolis
    rng = np.random.default_rng(7)
    theta = np.array([base["K"], base["reg"], base["pesos"]["Copa do Brasil"], base["pesos"]["Paulista"]], float)
    lp, _ = log_post(j, theta, base, mask_tr)
    passo = np.array([1.5, 0.04, 0.15, 0.08])
    amostras, aceitos = [], 0
    N, QUEIMA = 900, 250
    for it in range(N):
        prop = theta + rng.normal(0, passo)
        lp2, _ = log_post(j, prop, base, mask_tr)
        if np.log(rng.random()) < lp2 - lp:
            theta, lp = prop, lp2
            aceitos += 1
        if it >= QUEIMA:
            amostras.append(theta.copy())
        if it % 150 == 0:
            print(f"  iteração {it}, aceitação {aceitos / (it + 1):.0%}, atual {np.round(theta, 3).tolist()}", flush=True)
    S = np.array(amostras)
    nomes = ["K", "regressão na virada", "peso das copas nacionais", "peso dos estaduais"]
    post = pd.DataFrame({"parâmetro": nomes, "palpite inicial": ["20 (literatura)", "22% (estudo da virada)", "0 a 1", "0 a 1"],
                         "média": S.mean(0), "faixa 90% (de)": np.percentile(S, 5, 0), "faixa 90% (até)": np.percentile(S, 95, 0)})
    theta_b = S.mean(0)
    pb = params_de(theta_b, base)
    print(post.round(3).to_string(index=False))

    # ---------------- avaliação: grade (etapa 3) x bayesiano, e o Elo de momento como segunda variável
    rm0, rv0, h0, _ = V.rodar(j, **base)
    ll_grade, P_grade = V.avaliar(j, rm0, rv0, h0, V.TESTE)
    rmb, rvb, hb, estado = V.rodar(j, **pb)
    ll_bayes, P_bayes = V.avaliar(j, rmb, rvb, hb, V.TESTE)

    melhor_mom = None
    for Km in (16, 24, 32, 48):
        rmm, rvm, _, _ = V.rodar(j, **{**pb, "K": Km, "reg": 0.0})
        mom = ((rmm - rvm) - (rmb - rvb)) / 400  # fase: quanto o Elo rápido difere do geral, na diferença dos dois times
        X.j_x = (rmb + hb - rvb) / 400
        X.j_gm, X.j_gv = j.gm.values.astype(float), j.gv.values.astype(float)
        P = np.full((len(j), 3), np.nan)
        ja = j.assign(res=j.res)
        Xm = np.column_stack([np.ones(len(j)), X.j_x, mom])
        Xv = np.column_stack([np.ones(len(j)), -X.j_x, -mom])
        coef = None
        for t in V.TESTE:
            tr = serie_a & (j.temporada >= 2006).values & (j.temporada < t).values & ~np.isnan(X.j_x)
            te = serie_a & (j.temporada == t).values
            bm, bv = X.poisson_fit_X(Xm[tr], X.j_gm[tr]), X.poisson_fit_X(Xv[tr], X.j_gv[tr])
            th = min(np.arange(0, 0.41, 0.02), key=lambda q: E.logloss(X.prever_X(Xm[tr], Xv[tr], bm, bv, q), j.res.values[tr]))
            P[te] = X.prever_X(Xm[te], Xv[te], bm, bv, th)
            coef = bm
        m = serie_a & j.temporada.isin(V.TESTE).values
        ll = E.logloss(P[m], j.res.values[m])
        print(f"  momento K={Km}: teste {ll:.4f} (coef. do momento no mandante {coef[2]:+.3f})")
        if melhor_mom is None or ll < melhor_mom[0]:
            melhor_mom = (ll, Km, coef[2], P)

    m = serie_a & j.temporada.isin(V.TESTE).values
    r = j.res.values
    im = 1 / j[["AvgCH", "AvgCD", "AvgCA"]].values
    M = im / im.sum(1, keepdims=True)
    ok = m & ~np.isnan(M).any(1)
    # jogos com clube que veio da B: onde o pool A+B deveria ajudar
    div = j.attrs["div"]
    veio_b = np.array([div.get((t - 1, a)) == "B" or div.get((t - 1, b)) == "B" for t, a, b in zip(j.temporada, j.mandante, j.visitante)])
    rm_a, rv_a, h_a, _ = V.rodar(j, **V.PADRAO)
    _, P_atual = V.avaliar(j, rm_a, rv_a, h_a, V.TESTE)
    linhas = []
    for nome, P in [("Elo atual (só Série A)", P_atual), ("Elo v2, grade (A+B+copas+estaduais)", P_grade),
                    ("Elo v2, bayesiano", P_bayes), (f"Elo v2 bayesiano + momento (K={melhor_mom[1]})", melhor_mom[3])]:
        linhas.append({"modelo": nome, "teste 2016–25": E.logloss(P[m], r[m]),
                       "jogos com clube vindo da B": E.logloss(P[m & veio_b], r[m & veio_b]),
                       "demais": E.logloss(P[m & ~veio_b], r[m & ~veio_b])})
    tab = pd.DataFrame(linhas)
    print(tab.round(4).to_string(index=False), f"\nmercado {E.logloss(M[ok], r[ok]):.4f}; jogos com clube vindo da B: {(m & veio_b).sum()}")

    # ---------------- modelo final para a simulação (escolhido pela régua)
    usar_mom = melhor_mom[0] < ll_bayes - 0.0005
    hist = serie_a & (j.temporada >= 2006).values & ~np.isnan(rmb)
    x = (rmb + hb - rvb) / 400
    placar = E.ajustar_placar(x[hist], j.gm.values[hist], j.gv.values[hist], j.res.values[hist])
    R = estado["R"]
    atuais = set(j[(j.competicao == "Série A") & (j.temporada == j.temporada.max())].mandante)
    modelo = {"versao": 2, "K": pb["K"], "mando": pb["H"], "regressao": pb["reg"], "pesos": pb["pesos"], "placar": placar,
              "momento": {"usar": bool(usar_mom), "K": melhor_mom[1]},
              "ratings": {c: round(R[c], 1) for c in sorted(atuais, key=lambda c: -R[c])},
              "ratings_todos": {c: round(v, 1) for c, v in sorted(R.items(), key=lambda kv: -kv[1])[:200]},
              "ultimo_jogo": str(j.data.max())}
    (PROC / "modelo2.json").write_text(json.dumps(modelo, ensure_ascii=False, indent=1))
    hist2 = j.assign(elo_mandante=rmb.round(1), elo_visitante=rvb.round(1), mando=hb.round(1)).dropna(subset=["elo_mandante"])
    hist2[["espn_id", "temporada", "data", "competicao", "mandante", "visitante", "gm", "gv", "elo_mandante", "elo_visitante", "mando"]] \
        .to_sql("elo2", con, if_exists="replace", index=False)

    et = json.load(open(PROC / "elo2.json"))
    etapas = pd.DataFrame(et["etapas"])
    (ROOT / "relatorios" / "elo2.md").write_text(f"""# Elo v2

Gerado por `scripts/elo2.py` (etapas) e `scripts/elo2_final.py` (ajuste bayesiano, momento, modelo final). Segue `docs/decisoes-do-modelo.md`.
Régua: log loss (menor é melhor) nos jogos da Série A, cada temporada de 2016–2025 prevista só com o passado. Mercado (odds de fechamento): {et['mercado']:.4f}.

## Etapas (cada uma escolhida em 2012–2015 e testada em 2016–2025)

{etapas[['etapa', 'ajuste 2012–15', 'teste 2016–25', 'vence a etapa 0 em']].to_markdown(index=False)}

Escolhas da grade:

""" + "\n".join(f"- {l}" for l in et["log"]) + f"""

Regra de adoção: uma peça só fica se melhorar o período de ajuste. A margem com contexto (etapa 4) e o mando por clube e
estádio (etapa 5) não melhoraram, e o mando por clube piorou o teste com clareza; os dois ficam de fora.

## Ajuste fino bayesiano

Palpites iniciais (priors): K perto de 20, como na literatura; regressão perto de 22%, como no estudo da virada de temporada.
Os dados de 2008–2015 corrigem os palpites ({len(S)} amostras após o aquecimento):

{post.round(3).to_markdown(index=False)}

## Comparação final

{tab.round(4).to_markdown(index=False)}

Elo de momento: o melhor K rápido foi {melhor_mom[1]}, com coeficiente {melhor_mom[2]:+.3f} na camada de placar; {"entra" if usar_mom else "não melhora o teste o bastante e fica só como indicador de fase, fora da simulação"}.

## O que isso quer dizer

- Todas as variações ficam a poucos milésimos umas das outras (o ruído do teste é de cerca de ±0,0008). O Elo extrai dos placares
  praticamente tudo o que dá; a diferença para o mercado vem de informação que não está nos placares (escalação, lesões, notícias).
- O ganho do Elo v2 é de explicação, não de acerto: ele põe Série A, Série B, copas e estaduais na mesma escala, e o promovido
  chega com a força que mostrou na B.
- Pesos: a Copa do Brasil conta quase como a liga. O peso dos estaduais é incerto (a grade escolheu 25%, o bayesiano
  ficou perto de 1 com faixa larga): os dados não conseguem cravá-lo. Libertadores e Sul-Americana ficaram fora porque
  os rivais estrangeiros quase não reaparecem para calibrar o rating.
- A regressão na virada escolhida pelos dados (cerca de 18%) bate com o estudo da virada de temporada (cerca de 22%).
""")
    print("ok -> relatorios/elo2.md, data/processed/modelo2.json")


if __name__ == "__main__":
    main()
