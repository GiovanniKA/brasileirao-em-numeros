"""Elo dos clubes da Série A (2003-2026) + modelo de placar, com validação temporal.

Rating: Elo 1500, K com multiplicador de margem de gols, mando no resultado esperado,
regressão à média entre temporadas e valor fixo para quem entra na Série A.
Probabilidades: gols ~ Poisson(exp(a + b * diferença de Elo)), mandante e visitante,
com inflação dos empates (theta). Tudo "as-of": só usa jogos anteriores.

Uso: .venv/bin/python scripts/elo.py
Saídas: tabela `elo` no banco, data/processed/modelo.json, relatorios/elo.md (+ gráfico)
"""
import itertools
import json
import math
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "brasileirao.db"
AJUSTE = range(2006, 2016)   # escolha dos parâmetros do Elo (2003-05 = aquecimento)
TESTE = range(2016, 2026)    # walk-forward, uma temporada por vez
MAXG = 10                    # placar máximo considerado na Poisson


def carregar(con) -> pd.DataFrame:
    return pd.read_sql("""SELECT partida_id, temporada, rodada, data, mandante, visitante,
                                 gols_mandante AS gm, gols_visitante AS gv
                          FROM partidas WHERE status IS NULL OR status = 'finished'
                          ORDER BY data, partida_id""", con)


def mult_margem(dg: int) -> float:
    return 1.0 if dg <= 1 else 1.5 if dg == 2 else (11 + dg) / 8


def rodar_elo(j: pd.DataFrame, K: float, H: float, reg: float, novo: float):
    """Devolve ratings pré-jogo (mandante, visitante) e o dicionário final de ratings."""
    R, anteriores = {}, set()
    pre_m, pre_v = np.empty(len(j)), np.empty(len(j))
    temporada_atual = None
    for i, (t, m, v, gm, gv) in enumerate(zip(j.temporada, j.mandante, j.visitante, j.gm, j.gv)):
        if t != temporada_atual:  # virada de temporada
            clubes = set(j.mandante[j.temporada == t])
            R = {c: (1500 + (R[c] - 1500) * (1 - reg)) if c in anteriores and c in R else 1500 + novo
                 for c in clubes} if temporada_atual else {c: 1500.0 for c in clubes}
            anteriores, temporada_atual = clubes, t
        rm, rv = R[m], R[v]
        pre_m[i], pre_v[i] = rm, rv
        e = 1 / (1 + 10 ** (-(rm + H - rv) / 400))
        s = 1.0 if gm > gv else 0.5 if gm == gv else 0.0
        d = K * mult_margem(abs(gm - gv)) * (s - e)
        R[m], R[v] = rm + d, rv - d
    return pre_m, pre_v, R


def poisson_fit(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """log(mu) = a + b*x por Newton (IRLS)."""
    a, b = math.log(y.mean()), 0.0
    X = np.column_stack([np.ones_like(x), x])
    for _ in range(50):
        mu = np.exp(a + b * x)
        g = X.T @ (y - mu)
        Hs = X.T @ (X * mu[:, None])
        a, b = np.array([a, b]) + np.linalg.solve(Hs, g)
    return float(a), float(b)


def matriz_placar(lm: np.ndarray, lv: np.ndarray, theta: float) -> np.ndarray:
    """P(placar i x j) para cada jogo: (n, MAXG+1, MAXG+1), com empates inflados por (1+theta)."""
    k = np.arange(MAXG + 1)
    fat = np.array([math.factorial(i) for i in k])
    pm = np.exp(-lm[:, None]) * lm[:, None] ** k / fat
    pv = np.exp(-lv[:, None]) * lv[:, None] ** k / fat
    P = pm[:, :, None] * pv[:, None, :]
    P[:, k, k] *= 1 + theta
    return P / P.sum(axis=(1, 2), keepdims=True)


def prob_1x2(P: np.ndarray) -> np.ndarray:
    casa = np.tril(np.ones((MAXG + 1, MAXG + 1)), -1)  # i > j
    return np.column_stack([(P * casa).sum((1, 2)), np.trace(P, axis1=1, axis2=2), (P * casa.T).sum((1, 2))])


def ajustar_placar(x, gm, gv, res):
    a_m, b_m = poisson_fit(x, gm)
    a_v, b_v = poisson_fit(x, gv)
    lm, lv = np.exp(a_m + b_m * x), np.exp(a_v + b_v * x)
    melhor = min(np.arange(0, 0.41, 0.02), key=lambda th: logloss(prob_1x2(matriz_placar(lm, lv, th)), res))
    return {"a_m": a_m, "b_m": b_m, "a_v": a_v, "b_v": b_v, "theta": float(melhor)}


def prever(x, p):
    lm, lv = np.exp(p["a_m"] + p["b_m"] * x), np.exp(p["a_v"] + p["b_v"] * x)
    return prob_1x2(matriz_placar(lm, lv, p["theta"]))


def logloss(P, res) -> float:
    return float(-np.mean(np.log(np.clip(P[np.arange(len(res)), res], 1e-12, 1))))


def rps(P, res) -> float:
    """Ranked probability score para resultado ordenado (casa, empate, fora)."""
    O = np.zeros_like(P)
    O[np.arange(len(res)), res] = 1
    c = np.cumsum(P, 1)[:, :2] - np.cumsum(O, 1)[:, :2]
    return float(np.mean((c ** 2).sum(1) / 2))


def main() -> None:
    con = sqlite3.connect(DB)
    j = carregar(con)
    j["res"] = np.select([j.gm > j.gv, j.gm == j.gv], [0, 1], 2)

    # 1. parâmetros do Elo: melhor log loss em 2006-2015 (camada de placar ajustada nesse mesmo período)
    aj = j.temporada.isin(AJUSTE).values
    # mando medido, não buscado: aproveitamento do mandante em 2006-2015 convertido em pontos de Elo
    e_casa = (1 - j.res.values[aj] / 2).mean()  # 1 vitória, 0,5 empate, 0 derrota
    H = round(400 * math.log10(e_casa / (1 - e_casa)))
    grade = list(itertools.product([6, 8, 10, 12, 15, 20, 25, 30], [H], [0, 0.1, 0.2, 0.33, 0.5], [-60, -30, 0]))
    resultados = []
    for K, H, reg, novo in grade:
        pm, pv, _ = rodar_elo(j, K, H, reg, novo)
        x = ((pm - pv) / 400)[aj]
        p = ajustar_placar(x, j.gm.values[aj], j.gv.values[aj], j.res.values[aj])
        resultados.append((logloss(prever(x, p), j.res.values[aj]), K, H, reg, novo))
    ll, K, H, reg, novo = min(resultados)
    print(f"Elo escolhido em 2006-2015: K={K}, mando={H}, regressão={reg}, entrante={novo:+} (log loss {ll:.4f})")

    pm, pv, R = rodar_elo(j, K, H, reg, novo)
    j["elo_mandante"], j["elo_visitante"] = pm, pv
    j["x"] = (pm - pv) / 400

    # 2. walk-forward 2016-2025: camada de placar ajustada só com temporadas anteriores
    odds = pd.read_sql("SELECT partida_id, AvgCH, AvgCD, AvgCA, PSCH, PSCD, PSCA FROM odds", con)
    linhas, prev = [], []
    for t in TESTE:
        tr = j[(j.temporada >= 2006) & (j.temporada < t)]
        te = j[j.temporada == t]
        p = ajustar_placar(tr.x.values, tr.gm.values, tr.gv.values, tr.res.values)
        P = prever(te.x.values, p)
        base = np.bincount(tr.res, minlength=3) / len(tr)
        B = np.tile(base, (len(te), 1))
        o = te[["partida_id"]].merge(odds, on="partida_id", how="left")
        imp = 1 / o[["AvgCH", "AvgCD", "AvgCA"]].values
        M = imp / imp.sum(1, keepdims=True)
        ok = ~np.isnan(M).any(1)
        r = te.res.values
        linhas.append({"temporada": t, "jogos": len(te),
                       "logloss_taxas": logloss(B, r), "logloss_elo": logloss(P, r), "logloss_mercado": logloss(M[ok], r[ok]),
                       "rps_taxas": rps(B, r), "rps_elo": rps(P, r), "rps_mercado": rps(M[ok], r[ok]),
                       "acerto_elo": float((P.argmax(1) == r).mean()), "acerto_mercado": float((M[ok].argmax(1) == r[ok]).mean())})
        prev.append(pd.DataFrame(P, columns=["p_casa", "p_empate", "p_fora"], index=te.index))
    v = pd.DataFrame(linhas)
    P_teste = pd.concat(prev)

    # calibração do Elo no teste (por faixa de probabilidade prevista, para os 3 resultados)
    te = j.loc[P_teste.index]
    cal = []
    for k, nome in enumerate(["p_casa", "p_empate", "p_fora"]):
        f = pd.cut(P_teste[nome], [0, .1, .2, .3, .4, .5, .6, .7, .8, 1])
        g = pd.DataFrame({"prev": P_teste[nome], "obs": (te.res == k).astype(float), "f": f}).groupby("f", observed=True)
        cal.append(g.agg(prevista=("prev", "mean"), observada=("obs", "mean"), n=("obs", "size")).assign(resultado=nome[2:]))
    cal = pd.concat(cal).reset_index()

    # 3. modelo final (camada de placar com 2006 até o último jogo) para a simulação
    hist = j[j.temporada >= 2006]
    final = ajustar_placar(hist.x.values, hist.gm.values, hist.gv.values, hist.res.values)
    modelo = {"K": K, "mando": H, "regressao": reg, "entrante": novo, "placar": final,
              "ratings": {c: round(r, 1) for c, r in sorted(R.items(), key=lambda kv: -kv[1])},
              "ultimo_jogo": str(j.data.max())}
    (ROOT / "data" / "processed" / "modelo.json").write_text(json.dumps(modelo, ensure_ascii=False, indent=1))

    # 4. grava no banco: Elo pré-jogo + probabilidades (as-of) de todos os jogos
    j[["p_casa", "p_empate", "p_fora"]] = prever(j.x.values, final)
    j.loc[P_teste.index, ["p_casa", "p_empate", "p_fora"]] = P_teste.values  # no teste, as do walk-forward
    j[["partida_id", "temporada", "mandante", "visitante", "elo_mandante", "elo_visitante",
       "p_casa", "p_empate", "p_fora"]].round(4).to_sql("elo", con, if_exists="replace", index=False)

    relatorio(j, v, cal, modelo)
    print(v.round(4).to_string(index=False))


def relatorio(j, v, cal, modelo):
    out = ROOT / "relatorios"
    (out / "img").mkdir(parents=True, exist_ok=True)
    # trajetória de rating dos clubes mais fortes hoje
    longa = pd.concat([j[["data", "mandante", "elo_mandante"]].set_axis(["data", "clube", "elo"], axis=1),
                       j[["data", "visitante", "elo_visitante"]].set_axis(["data", "clube", "elo"], axis=1)])
    longa["data"] = pd.to_datetime(longa.data)
    top = list(modelo["ratings"])[:6]
    plt.figure(figsize=(10, 4))
    for c in top:
        s = longa[longa.clube == c].sort_values("data").set_index("data").elo.resample("QE").last().dropna()
        plt.plot(s.index, s.values, label=c, lw=1.6)
    plt.axhline(1500, color="#999", lw=0.8, ls="--")
    plt.legend(frameon=False, ncol=3, fontsize=9)
    plt.title("Elo pré-jogo dos 6 clubes mais fortes hoje (fim de trimestre)", loc="left")
    plt.gca().spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.savefig(out / "img" / "elo_trajetoria.png", dpi=120)
    plt.close()

    plt.figure(figsize=(4.5, 4.5))
    for nome, cor in [("casa", "#2f855a"), ("empate", "#718096"), ("fora", "#c53030")]:
        c = cal[cal.resultado == nome]
        plt.plot(c.prevista, c.observada, marker="o", label=nome, color=cor)
    plt.plot([0, 1], [0, 1], color="#999", lw=0.8, ls="--")
    plt.xlabel("probabilidade prevista"); plt.ylabel("frequência observada")
    plt.title("Calibração do Elo, 2016–2025", loc="left"); plt.legend(frameon=False)
    plt.gca().spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.savefig(out / "img" / "elo_calibracao.png", dpi=120)
    plt.close()

    media = v[["logloss_taxas", "logloss_elo", "logloss_mercado", "rps_taxas", "rps_elo", "rps_mercado",
               "acerto_elo", "acerto_mercado"]].mean()
    rk = pd.DataFrame(list(modelo["ratings"].items()), columns=["clube", "elo"])
    atuais = pd.read_sql("SELECT DISTINCT mandante AS clube FROM partidas WHERE temporada = 2026",
                         sqlite3.connect(DB)).clube
    rk = rk[rk.clube.isin(atuais)].reset_index(drop=True)
    rk.index += 1
    p = modelo["placar"]
    txt = f"""# Elo do Brasileirão

Gerado por `scripts/elo.py`. Ratings em escala 1500, sempre **pré-jogo** (só jogos anteriores entram no cálculo).

## Modelo

- **Elo:** K = {modelo['K']} × multiplicador de margem (1 / 1,5 / (11+saldo)/8), mando = {modelo['mando']} pontos, regressão de {modelo['regressao']:.0%} à média entre temporadas, clube que entra na Série A começa em {1500 + modelo['entrante']:.0f}.
- **Parâmetros escolhidos** só com 2006–2015 (2003–05 aquecem os ratings), por log loss.
- **Probabilidades:** gols do mandante ~ Poisson(exp({p['a_m']:.3f} + {p['b_m']:.3f}·Δ)), do visitante ~ Poisson(exp({p['a_v']:.3f} + {p['b_v']:.3f}·Δ)), Δ = diferença de Elo / 400; empates inflados por {p['theta']:.2f}.

## Validação 2016–2025 (walk-forward, uma temporada por vez)

Média das 10 temporadas (menor é melhor em log loss e RPS):

| Modelo | Log loss | RPS | Acerto do favorito |
|---|---|---|---|
| Taxas históricas (casa/empate/fora) | {media.logloss_taxas:.4f} | {media.rps_taxas:.4f} | – |
| **Elo** | **{media.logloss_elo:.4f}** | **{media.rps_elo:.4f}** | {media.acerto_elo:.1%} |
| Mercado (odds médias de fechamento) | {media.logloss_mercado:.4f} | {media.rps_mercado:.4f} | {media.acerto_mercado:.1%} |

Por temporada:

{v[['temporada', 'logloss_taxas', 'logloss_elo', 'logloss_mercado']].round(4).to_markdown(index=False)}

As odds de fechamento já incorporam escalação, desfalques e notícias até o apito; o Elo só sabe placares. Ficar perto delas é o teto realista para um modelo só de resultados.

![Calibração](img/elo_calibracao.png)

## Ratings atuais (clubes de 2026, após {modelo['ultimo_jogo']})

{rk.round(0).to_markdown()}

![Trajetória](img/elo_trajetoria.png)

## Limites

Sem elenco, lesões, técnico ou calendário (Libertadores, Copa do Brasil). Punições do STJD não entram. Clube promovido entra com valor fixo, sem olhar a Série B.
"""
    (out / "elo.md").write_text(txt)


if __name__ == "__main__":
    main()
