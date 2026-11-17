"""Simula o restante da temporada (Monte Carlo) com o Elo + modelo de placar de scripts/elo.py.

Cada simulação sorteia o placar de cada jogo restante, atualiza o Elo jogo a jogo (um time que
embala fica mais forte no resto da simulação) e ordena a tabela por pontos, vitórias, saldo e gols pró.

Uso: .venv/bin/python scripts/simular.py [temporada] [n_simulacoes]
Saídas: tabela `simulacao` no banco e relatorios/simulacao_<temporada>.md (+ gráfico)
"""
import json
import sqlite3
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from elo import MAXG, matriz_placar, mult_margem

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "brasileirao.db"


def main() -> None:
    temporada = int(sys.argv[1]) if len(sys.argv) > 1 else 2026
    N = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
    rng = np.random.default_rng(2026)
    modelo = json.loads((ROOT / "data" / "processed" / "modelo.json").read_text())
    con = sqlite3.connect(DB)

    tab = pd.read_sql(f"SELECT clube, pontos, vitorias, saldo, gols_pro, jogos FROM classificacao WHERE temporada = {temporada}", con)
    jogos = pd.read_sql(f"""SELECT rodada, data, mandante, visitante FROM partidas
                            WHERE temporada = {temporada} AND status = 'notstarted' ORDER BY data, partida_id""", con)
    clubes = list(tab.clube)
    ix = {c: i for i, c in enumerate(clubes)}
    print(f"{len(jogos)} jogos restantes, {N} simulações")

    pts = np.tile(tab.pontos.values, (N, 1)).astype(float)
    vit = np.tile(tab.vitorias.values, (N, 1)).astype(float)
    sal = np.tile(tab.saldo.values, (N, 1)).astype(float)
    gp = np.tile(tab.gols_pro.values, (N, 1)).astype(float)
    R = np.tile([modelo["ratings"][c] for c in clubes], (N, 1)).astype(float)
    p, K, H = modelo["placar"], modelo["K"], modelo["mando"]
    margem = np.array([mult_margem(d) for d in range(2 * MAXG + 1)])

    for m, v in zip(jogos.mandante, jogos.visitante):
        a, b = ix[m], ix[v]
        x = (R[:, a] - R[:, b]) / 400
        lm, lv = np.exp(p["a_m"] + p["b_m"] * x), np.exp(p["a_v"] + p["b_v"] * x)
        P = matriz_placar(lm, lv, p["theta"]).reshape(N, -1)
        k = (P.cumsum(1) < rng.random((N, 1))).sum(1).clip(max=P.shape[1] - 1)
        gm, gv = k // (MAXG + 1), k % (MAXG + 1)
        s = np.where(gm > gv, 1.0, np.where(gm == gv, 0.5, 0.0))
        pts[:, a] += np.where(gm > gv, 3, gm == gv); pts[:, b] += np.where(gv > gm, 3, gm == gv)
        vit[:, a] += gm > gv; vit[:, b] += gv > gm
        sal[:, a] += gm - gv; sal[:, b] += gv - gm
        gp[:, a] += gm; gp[:, b] += gv
        e = 1 / (1 + 10 ** (-(R[:, a] + H - R[:, b]) / 400))
        d = K * margem[np.abs(gm - gv)] * (s - e)
        R[:, a] += d; R[:, b] -= d

    chave = pts * 1e9 + vit * 1e6 + (sal + 500) * 1e3 + gp  # critérios de desempate em ordem
    pos = (-chave).argsort(1).argsort(1) + 1  # posição de cada clube em cada simulação
    n = len(clubes)
    res = pd.DataFrame({
        "clube": clubes, "pontos_hoje": tab.pontos.values, "jogos_restantes": 38 - tab.jogos.values,
        "pontos_medio": pts.mean(0).round(1),
        "pontos_p5": np.percentile(pts, 5, 0), "pontos_p95": np.percentile(pts, 95, 0),
        "titulo": (pos == 1).mean(0), "top4": (pos <= 4).mean(0), "top6": (pos <= 6).mean(0),
        "rebaixamento": (pos > n - 4).mean(0), "posicao_media": pos.mean(0).round(1),
    }).sort_values(["pontos_medio", "titulo"], ascending=False)
    res.insert(0, "temporada", temporada)
    res.to_sql("simulacao", con, if_exists="replace", index=False)

    dist = pd.DataFrame([(pos[:, ix[c]] == k).mean() for c in res.clube for k in range(1, n + 1)])
    dist = pd.DataFrame(dist.values.reshape(n, n), index=res.clube, columns=range(1, n + 1))
    relatorio(res, dist, jogos, temporada, N, modelo)
    print(res[["clube", "pontos_hoje", "pontos_medio", "titulo", "top4", "top6", "rebaixamento"]].round(3).to_string(index=False))


def relatorio(res, dist, jogos, temporada, N, modelo):
    out = ROOT / "relatorios"
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.imshow(dist.values, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(dist.columns)), dist.columns)
    ax.set_yticks(range(len(dist.index)), dist.index)
    for i in range(dist.shape[0]):
        for k in range(dist.shape[1]):
            v = dist.values[i, k]
            if v >= 0.005:
                ax.text(k, i, f"{v:.0%}", ha="center", va="center", fontsize=7, color="white" if v > 0.5 else "#1a202c")
    ax.axvline(4.5, color="#2f855a", lw=1); ax.axvline(6.5, color="#2f855a", lw=1, ls="--")
    ax.axvline(len(dist.columns) - 4.5, color="#c53030", lw=1)
    ax.set_xlabel("posição final")
    ax.set_title(f"Probabilidade de cada posição final, {temporada} ({N:,} simulações)".replace(",", "."), loc="left")
    plt.tight_layout()
    plt.savefig(out / "img" / f"simulacao_{temporada}.png", dpi=120)
    plt.close()

    t = res.copy()
    for c in ["titulo", "top4", "top6", "rebaixamento"]:
        t[c] = t[c].map(lambda v: "<0,1%" if 0 < v < 0.001 else "0%" if v == 0 else f"{v:.1%}".replace(".", ","))
    t["faixa_pontos"] = t.pontos_p5.astype(int).astype(str) + "–" + t.pontos_p95.astype(int).astype(str)
    t = t[["clube", "pontos_hoje", "jogos_restantes", "pontos_medio", "faixa_pontos", "titulo", "top4", "top6", "rebaixamento"]]
    txt = f"""# Simulação do Brasileirão {temporada}

Gerado por `scripts/simular.py` em cima de `scripts/elo.py` (dados até {modelo['ultimo_jogo']}). {len(jogos)} jogos restantes, {N:,} simulações.

Cada simulação sorteia o placar de cada jogo pelo modelo de Poisson do Elo e atualiza o Elo dentro da própria simulação. Desempate: pontos, vitórias, saldo, gols pró (confronto direto e cartões não entram).

{t.to_markdown(index=False)}

`faixa_pontos` vai do percentil 5 ao 95. `top4`/`top6` medem posição na tabela, não vaga garantida: a distribuição de vagas da Libertadores muda quando campeões da Copa do Brasil ou da própria Libertadores terminam no G6.

![Posições](img/simulacao_{temporada}.png)

## Limites

O modelo só sabe placares: não vê elenco, lesões, suspensões, troca de técnico nem a disputa simultânea de outras competições (que pesa na reta final). As probabilidades de 2016–2025 ficaram calibradas, mas atrás das odds de fechamento (ver `relatorios/elo.md`).
"""
    (out / f"simulacao_{temporada}.md").write_text(txt.replace(f"{N:,}", f"{N:,}".replace(",", ".")))


if __name__ == "__main__":
    main()
