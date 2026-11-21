"""Modelo complexo (gradient boosting) lado a lado com o simples, mesma régua.

Simples: Elo v2 + força da escalação numa camada de Poisson (cada peça explicável).
Complexo: HistGradientBoosting (árvores em sequência) com as mesmas informações e mais algumas, todas
conhecidas antes do apito: Elo v2 (com mando), Elo de momento, força da escalação, descanso, jogos nos
últimos 14 dias, jogo de outra competição em até 3 dias, "nada em jogo" e distância da viagem.
Árvores rasas, com parada antecipada num pedaço separado do treino (sem olhar o teste). Teste: 2016-2025, cada temporada treinada só com o passado (desde 2013).

Uso: .venv/bin/python scripts/modelo_complexo.py  -> relatorios/modelo_complexo.md
"""
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance

import elo as E
import elo2 as V
import experimentos as X

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
TESTE = range(2016, 2026)


def montar(con):
    j = X.carregar(con)
    j["espn_id"] = pd.read_sql("SELECT partida_id, espn_id FROM partidas", con).set_index("partida_id").espn_id.reindex(j.partida_id).values
    # Elo v2 (parâmetros do ajuste bayesiano) e momento
    m2 = json.load(open(PROC / "modelo2.json"))
    jv = V.carregar(con)
    prm = {**V.PADRAO, "K": m2["K"], "reg": m2["regressao"], "pesos": m2["pesos"], "H": m2["mando"]}
    rm, rv, h, _ = V.rodar(jv, **prm)
    rmm, rvm, _, _ = V.rodar(jv, **{**prm, "K": 16, "reg": 0.0})
    jv = jv.assign(x_elo=(rm + h - rv) / 400, momento=((rmm - rvm) - (rm - rv)) / 400)
    j = j.merge(jv[jv.competicao == "Série A"][["espn_id", "x_elo", "momento"]].dropna(subset=["espn_id"]), on="espn_id", how="left")
    # escalação
    idx = X.indice_escalacao(con)
    for lado, col in (("m", "mandante"), ("v", "visitante")):
        j[f"esc_{lado}"] = j[["partida_id", col]].merge(idx, left_on=["partida_id", col], right_on=["partida_id", "clube"], how="left").idx.values
    # calendário
    cal = X.calendario(con, j)
    for lado, col in (("m", "mandante"), ("v", "visitante")):
        c = j[["partida_id", col]].merge(cal, left_on=["partida_id", col], right_on=["partida_id", "clube"], how="left")
        for f in ("descanso", "jogos_14d", "outra_em_3d"):
            j[f"{f}_{lado}"] = c[f].values
    j["nada_m"], j["nada_v"] = X.nada_em_jogo(j)
    j["dist"] = [X.distancia_km(m, v) / 1000 if m in X.COORD and v in X.COORD else np.nan for m, v in zip(j.mandante, j.visitante)]
    return j


FEATS = ["x_elo", "momento", "esc_m", "esc_v", "descanso_m", "descanso_v", "jogos_14d_m", "jogos_14d_v",
         "outra_em_3d_m", "outra_em_3d_v", "nada_m", "nada_v", "dist"]
NOMES = {"x_elo": "Elo v2 (com mando)", "momento": "Elo de momento", "esc_m": "escalação do mandante", "esc_v": "escalação do visitante",
         "descanso_m": "descanso do mandante", "descanso_v": "descanso do visitante", "jogos_14d_m": "jogos em 14 dias (mandante)",
         "jogos_14d_v": "jogos em 14 dias (visitante)", "outra_em_3d_m": "outra competição em 3 dias (mandante)",
         "outra_em_3d_v": "outra competição em 3 dias (visitante)", "nada_m": "mandante sem nada em jogo",
         "nada_v": "visitante sem nada em jogo", "dist": "distância da viagem"}


def main():
    con = sqlite3.connect(E.DB)
    j = montar(con)
    j = j[j.temporada >= 2013].dropna(subset=["x_elo"]).reset_index(drop=True)
    r = j.res.values
    P = {k: np.full((len(j), 3), np.nan) for k in ("simples", "complexo")}
    imp = []
    for t in TESTE:
        tr, te = (j.temporada < t).values, (j.temporada == t).values
        # simples: Poisson com Elo v2 + escalação
        ok = tr & j.esc_m.notna().values & j.esc_v.notna().values
        dm, dv = np.nan_to_num(j.esc_m.values - 10), np.nan_to_num(j.esc_v.values - 10)
        Xm = np.column_stack([np.ones(len(j)), j.x_elo, dm, dv])
        Xv = np.column_stack([np.ones(len(j)), -j.x_elo, dv, dm])
        bm, bv = X.poisson_fit_X(Xm[ok], j.gm.values[ok].astype(float)), X.poisson_fit_X(Xv[ok], j.gv.values[ok].astype(float))
        th = min(np.arange(0, 0.41, 0.02), key=lambda q: E.logloss(X.prever_X(Xm[ok], Xv[ok], bm, bv, q), r[ok]))
        P["simples"][te] = X.prever_X(Xm[te], Xv[te], bm, bv, th)
        # complexo
        # para de aprender quando um pedaço separado do treino deixa de melhorar (não olha o teste)
        gb = HistGradientBoostingClassifier(max_depth=2, learning_rate=0.03, max_iter=600, l2_regularization=1.0,
                                            min_samples_leaf=80, early_stopping=True, validation_fraction=0.2,
                                            n_iter_no_change=30, scoring="loss", random_state=0)
        gb.fit(j.loc[tr, FEATS], r[tr])
        P["complexo"][te] = gb.predict_proba(j.loc[te, FEATS])
        if t == max(TESTE):
            pi = permutation_importance(gb, j.loc[te, FEATS], r[te], scoring="neg_log_loss", n_repeats=5, random_state=0)
            imp = sorted(zip(FEATS, pi.importances_mean), key=lambda z: -z[1])
    P["média dos dois"] = (P["simples"] + P["complexo"]) / 2
    te = j.temporada.isin(TESTE).values
    o = pd.read_sql("SELECT partida_id, AvgCH, AvgCD, AvgCA FROM odds", con)
    M = j[["partida_id"]].merge(o, on="partida_id", how="left")[["AvgCH", "AvgCD", "AvgCA"]].values
    M = (1 / M) / (1 / M).sum(1, keepdims=True)
    ok = te & ~np.isnan(M).any(1)
    linhas = []
    for k, Pk in P.items():
        vence = sum(E.logloss(Pk[(j.temporada == t).values], r[(j.temporada == t).values])
                    < E.logloss(P["simples"][(j.temporada == t).values], r[(j.temporada == t).values]) for t in TESTE)
        linhas.append({"modelo": k, "log loss": E.logloss(Pk[te], r[te]), "RPS": E.rps(Pk[te], r[te]),
                       "acerto do favorito": (Pk[te].argmax(1) == r[te]).mean(), "vence o simples em": vence})
    linhas.append({"modelo": "mercado (odds)", "log loss": E.logloss(M[ok], r[ok]), "RPS": E.rps(M[ok], r[ok]),
                   "acerto do favorito": (M[ok].argmax(1) == r[ok]).mean(), "vence o simples em": None})
    tab = pd.DataFrame(linhas)
    print(tab.round(4).to_string(index=False))
    imp_t = pd.DataFrame([{"informação": NOMES[f], "quanto piora sem ela": v} for f, v in imp])
    print(imp_t.round(4).to_string(index=False))
    (ROOT / "relatorios" / "modelo_complexo.md").write_text(f"""# Modelo simples x modelo complexo

Gerado por `scripts/modelo_complexo.py`. Jogos da Série A; cada temporada de 2016–2025 prevista com modelos treinados só no passado (desde 2013).

- **Simples:** Elo v2 + força da escalação numa camada de Poisson. Cada peça tem um porquê.
- **Complexo:** gradient boosting (centenas de árvores pequenas em sequência) com 13 informações conhecidas antes do apito.

{tab.round(4).to_markdown(index=False)}

## O que o modelo complexo usa (temporada 2025)

Quanto o log loss piora quando a informação é embaralhada (maior = mais importante):

{imp_t.round(4).to_markdown(index=False)}

## Leitura

O modelo simples ganha do complexo em todas as temporadas. Com cerca de 4 mil jogos de treino e resultados muito
ruidosos, as árvores aprendem detalhes que não se repetem; o Elo já resume quase toda a informação útil, e a escalação
é a única peça extra que ajuda de verdade. A média dos dois também fica atrás do simples. Fica o simples (Elo v2 +
escalação) como modelo de previsão; o complexo segue no repositório como comparação.
""")


if __name__ == "__main__":
    main()
