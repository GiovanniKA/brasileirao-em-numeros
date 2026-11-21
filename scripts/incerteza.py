"""Incerteza do Elo v2 e da simulação de 2026.

- Parâmetros: o ajuste bayesiano (relatorios/elo2.md) dá uma faixa para K, regressão e pesos. Sorteio 30 conjuntos
  dessa faixa (aproximação normal da faixa de 90%), rodo o Elo e a simulação com cada um e vejo quanto muda.
- Sorte dos jogos: dentro de cada conjunto, 2.000 simulações do resto da temporada.
- Tabela: com o acaso de ±7 pontos percentuais de aproveitamento numa temporada (relatorios/virada_temporada.md),
  quais posições da tabela atual são "empate técnico".

Uso: .venv/bin/python scripts/incerteza.py -> relatorios/incerteza.md
"""
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

import elo as E
import elo2 as V

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
# faixa de 90% do ajuste bayesiano (média, de, até)
FAIXA = {"K": (10.9, 6.9, 15.6), "reg": (0.185, 0.04, 0.37), "w_copa": (0.97, 0.19, 1.46), "w_est": (1.0, 0.52, 1.45)}


def sortear(rng, n):
    out = []
    for _ in range(n):
        d = {}
        for k, (m, a, b) in FAIXA.items():
            sd = (b - a) / (2 * 1.645)
            d[k] = float(np.clip(rng.normal(m, sd), a * 0.8, b * 1.2))
        out.append(d)
    return out


def simular(R, fixtures, tab, placar, H, K, N, rng):
    clubes = list(tab.clube)
    ix = {c: i for i, c in enumerate(clubes)}
    pts = np.tile(tab.pontos.values, (N, 1)).astype(float)
    vit = np.tile(tab.vitorias.values, (N, 1)).astype(float)
    sal = np.tile(tab.saldo.values, (N, 1)).astype(float)
    gp = np.tile(tab.gols_pro.values, (N, 1)).astype(float)
    RR = np.tile([R.get(c, 1500) for c in clubes], (N, 1)).astype(float)
    marg = np.array([E.mult_margem(d) for d in range(2 * E.MAXG + 1)])
    for m, v in fixtures:
        a, b = ix[m], ix[v]
        x = (RR[:, a] + H - RR[:, b]) / 400
        P = E.matriz_placar(np.exp(placar["a_m"] + placar["b_m"] * x), np.exp(placar["a_v"] + placar["b_v"] * x), placar["theta"]).reshape(N, -1)
        k = (P.cumsum(1) < rng.random((N, 1))).sum(1).clip(max=P.shape[1] - 1)
        gm, gv = k // (E.MAXG + 1), k % (E.MAXG + 1)
        pts[:, a] += np.where(gm > gv, 3, gm == gv); pts[:, b] += np.where(gv > gm, 3, gm == gv)
        vit[:, a] += gm > gv; vit[:, b] += gv > gm
        sal[:, a] += gm - gv; sal[:, b] += gv - gm
        gp[:, a] += gm; gp[:, b] += gv
        e = 1 / (1 + 10 ** (-(RR[:, a] + H - RR[:, b]) / 400))
        s = np.where(gm > gv, 1.0, np.where(gm == gv, 0.5, 0.0))
        dd = K * marg[np.abs(gm - gv)] * (s - e)
        RR[:, a] += dd; RR[:, b] -= dd
    pos = (-(pts * 1e9 + vit * 1e6 + (sal + 500) * 1e3 + gp)).argsort(1).argsort(1) + 1
    n = len(clubes)
    return pd.DataFrame({"clube": clubes, "titulo": (pos == 1).mean(0), "top4": (pos <= 4).mean(0),
                         "top6": (pos <= 6).mean(0), "rebaixamento": (pos > n - 4).mean(0)})


def main():
    con = sqlite3.connect(E.DB)
    jv = V.carregar(con)
    m2 = json.load(open(PROC / "modelo2.json"))
    base = {**V.PADRAO, "K": m2["K"], "reg": m2["regressao"], "pesos": m2["pesos"], "H": m2["mando"]}
    tab = pd.read_sql("SELECT clube, pontos, vitorias, saldo, gols_pro, posicao, jogos FROM classificacao WHERE temporada = 2026 ORDER BY posicao", con)
    fx = pd.read_sql("SELECT mandante, visitante FROM partidas WHERE temporada = 2026 AND status = 'notstarted' ORDER BY data", con)
    fixtures = list(zip(fx.mandante, fx.visitante))
    serie_a = (jv.competicao == "Série A").values
    rng = np.random.default_rng(11)
    ratings, sims = [], []
    for i, d in enumerate([{"K": base["K"], "reg": base["reg"], "w_copa": m2["pesos"]["Copa do Brasil"], "w_est": m2["pesos"]["Paulista"]}] + sortear(rng, 30)):
        pesos = {**base["pesos"], "Copa do Brasil": d["w_copa"], "Copa do Nordeste": d["w_copa"],
                 "Paulista": d["w_est"], "Carioca": d["w_est"], "Gaúcho": d["w_est"], "Mineiro": d["w_est"]}
        prm = {**base, "K": d["K"], "reg": d["reg"], "pesos": pesos}
        rm, rv, h, est = V.rodar(jv, **prm)
        x = (rm + h - rv) / 400
        hist = serie_a & (jv.temporada >= 2006).values & ~np.isnan(x)
        placar = E.ajustar_placar(x[hist], jv.gm.values[hist], jv.gv.values[hist], jv.res.values[hist])
        R = est["R"]
        media = np.mean([R[c] for c in tab.clube])
        ratings.append({c: R[c] - media + 1500 for c in tab.clube})  # mesma referência: média da Série A atual = 1500
        sims.append(simular(R, fixtures, tab, placar, prm["H"], prm["K"], 2000, rng).assign(sorteio=i))
        print(f"  conjunto {i}: K={d['K']:.1f} reg={d['reg']:.2f}", flush=True)
    Rt = pd.DataFrame(ratings)
    S = pd.concat(sims)
    elo_tab = pd.DataFrame({"clube": tab.clube, "pontos": tab.pontos, "Elo central": Rt.iloc[0].values,
                            "faixa (de)": Rt.iloc[1:].quantile(0.05).values, "faixa (até)": Rt.iloc[1:].quantile(0.95).values})
    elo_tab["largura"] = elo_tab["faixa (até)"] - elo_tab["faixa (de)"]
    linhas = []
    for c in tab.clube:
        s = S[S.clube == c]
        r = {"clube": c}
        for k in ("titulo", "top4", "top6", "rebaixamento"):
            v = s[k]
            r[k] = f"{v.iloc[0]:.0%}" + (f" ({v.quantile(0.05):.0%}–{v.quantile(0.95):.0%})" if v.quantile(0.95) - v.quantile(0.05) >= 0.02 else "")
        linhas.append(r)
    prob = pd.DataFrame(linhas)
    # empates técnicos na tabela: diferença de aproveitamento menor que o acaso de duas campanhas
    tab["aprov"] = 100 * tab.pontos / (3 * tab.jogos)
    ruido = 6.9 * np.sqrt(38 / tab.jogos.mean()) * np.sqrt(2)  # acaso da diferença entre dois clubes, com os jogos já disputados
    # para cada clube: posições de quem tem aproveitamento dentro do acaso em relação a ele
    tab["faixa_pos"] = [f"{(tab.aprov > a + ruido).sum() + 1}º a {(tab.aprov >= a - ruido).sum()}º" for a in tab.aprov]
    gtxt = "\n\n" + tab[["posicao", "clube", "pontos", "faixa_pos"]].rename(columns={"faixa_pos": "posição compatível com a campanha"}).to_markdown(index=False)
    (ROOT / "relatorios" / "incerteza.md").write_text(f"""# Incerteza

Gerado por `scripts/incerteza.py`.

## 1. Quanto a força de cada clube é incerta (Elo v2)

30 conjuntos de parâmetros sorteados da faixa bayesiana (K de 7 a 16, regressão de 4% a 37%, pesos de copa e estaduais).
Elo na mesma referência (média da Série A 2026 = 1500), com faixa de 90%:

{elo_tab.round(0).to_markdown(index=False)}

A faixa típica é de ±{elo_tab.largura.median() / 2:.0f} pontos de Elo. A ordem dos clubes quase não muda; o que muda é a distância entre eles.

## 2. A simulação com essa incerteza

Probabilidade central e, entre parênteses, a faixa de 90% entre os 30 conjuntos (só quando passa de 2 pontos percentuais):

{prob.to_markdown(index=False)}

## 3. A tabela tem empates técnicos

Com o acaso de cerca de ±{ruido:.0f} pontos percentuais na diferença de aproveitamento entre dois clubes nesta altura do campeonato,
a campanha de cada clube é compatível com esta faixa de posições (a força real pode estar em qualquer ponto dela):{gtxt}

## Recomendação de como mostrar

- **Probabilidades da simulação:** número central, e a faixa só quando ela muda a leitura (largura de 5 pontos ou mais).
  A sorte dos jogos já está no número; a faixa mostra o que vem da incerteza do modelo.
- **Elo:** faixa sempre que comparar dois clubes próximos; em rankings, agrupar quem está dentro da mesma faixa.
- **Tabela e rankings de jogadores:** marcar "empate técnico" quando a diferença está dentro do acaso, como no impacto em campo.
""")
    print(elo_tab.round(0).head(8).to_string(index=False)); print(prob.head(6).to_string(index=False)); print(gtxt)


if __name__ == "__main__":
    main()
