"""Simula o restante da temporada (Monte Carlo) com o Elo + modelo de placar de scripts/elo.py.

Cada simulação sorteia o placar de cada jogo restante, atualiza o Elo jogo a jogo (um time que
embala fica mais forte no resto da simulação) e ordena a tabela por pontos, vitórias, saldo e gols pró.

Uso: .venv/bin/python scripts/simular.py [temporada] [n_simulacoes]
Saídas: tabela `simulacao` no banco e relatorios/simulacao_<temporada>.md (+ gráfico)
"""
import gzip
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
from rebaixado import PENALIDADE

ROOT = Path(__file__).resolve().parent.parent
import os
DB = Path(os.environ.get("BRASILEIRAO_DB", ROOT / "data" / "brasileirao.db"))


def main() -> None:
    temporada = int(sys.argv[1]) if len(sys.argv) > 1 else 2026
    N = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
    rng = np.random.default_rng(2026)
    # Elo v2 (scripts/elo2_final.py) quando existir; senão o Elo original
    m2 = ROOT / "data" / "processed" / "modelo2.json"
    modelo = json.loads((m2 if m2.exists() else ROOT / "data" / "processed" / "modelo.json").read_text())
    v2 = modelo.get("versao") == 2  # no v2 a camada de placar foi ajustada com o mando dentro da diferença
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

    resta = (38 - tab.jogos.values).astype(float)  # jogos que faltam de cada clube, para saber quem já caiu
    n_cl = len(clubes)
    caiu = lambda c: (pts > (pts[:, c] + 3 * resta[c])[:, None]).sum(1) >= n_cl - 3
    for j, (m, v) in enumerate(zip(jogos.mandante, jogos.visitante)):
        a, b = ix[m], ix[v]
        # quem já caiu rende bem abaixo do Elo (scripts/rebaixado.py): só na chance do jogo, o rating segue igual
        x = (R[:, a] + (H if v2 else 0) - R[:, b] - PENALIDADE * caiu(a) + PENALIDADE * caiu(b)) / 400
        lm, lv = np.exp(p["a_m"] + p["b_m"] * x), np.exp(p["a_v"] + p["b_v"] * x)
        P = matriz_placar(lm, lv, p["theta"]).reshape(N, -1)
        k = (P.cumsum(1) < rng.random((N, 1))).sum(1).clip(max=P.shape[1] - 1)
        gm, gv = k // (MAXG + 1), k % (MAXG + 1)
        s = np.where(gm > gv, 1.0, np.where(gm == gv, 0.5, 0.0))
        pts[:, a] += np.where(gm > gv, 3, gm == gv); pts[:, b] += np.where(gv > gm, 3, gm == gv)
        vit[:, a] += gm > gv; vit[:, b] += gv > gm
        sal[:, a] += gm - gv; sal[:, b] += gv - gm
        gp[:, a] += gm; gp[:, b] += gv
        resta[a] -= 1; resta[b] -= 1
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
        "titulo": (pos == 1).mean(0), "top4": (pos <= 4).mean(0), "top5": (pos <= 5).mean(0), "top6": (pos <= 6).mean(0),
        "rebaixamento": (pos > n - 4).mean(0), "posicao_media": pos.mean(0).round(1),
        "pos_p5": np.percentile(pos, 5, 0), "pos_p95": np.percentile(pos, 95, 0),
    })
    vg, finais, cortes, direta, pre, camp = libertadores(pos, clubes, modelo, con, rng)
    jogos.reset_index(drop=True).rename_axis("i").reset_index()[["i", "rodada", "data", "mandante", "visitante"]] \
        .to_sql("sim_jogos", con, if_exists="replace", index=False)  # para a simulação à mão do painel
    res = res.join(vg, on="clube").sort_values(["pontos_medio", "titulo"], ascending=False)
    res.insert(0, "temporada", temporada)
    res.to_sql("simulacao", con, if_exists="replace", index=False)
    finais.to_sql("simulacao_finais", con, if_exists="replace", index=False)
    cortes.to_sql("simulacao_corte", con, if_exists="replace", index=False)
    pd.DataFrame([{"temporada": temporada, "n_simulacoes": N, "jogos_restantes": len(jogos), "dados_ate": modelo["ultimo_jogo"][:10],
                   "jogos_disputados": int(pd.read_sql(f"SELECT COUNT(*) n FROM partidas WHERE temporada = {temporada} AND status = 'finished'", con).n[0])}]) \
        .to_sql("simulacao_meta", con, if_exists="replace", index=False)
    print(finais.to_string(index=False)); print(cortes.to_string(index=False))

    dist = pd.DataFrame([(pos[:, ix[c]] == k).mean() for c in res.clube for k in range(1, n + 1)])
    dist = pd.DataFrame(dist.values.reshape(n, n), index=res.clube, columns=range(1, n + 1))
    relatorio(res, dist, jogos, temporada, N, modelo)
    print(res[["clube", "pontos_hoje", "pontos_medio", "titulo", "top4", "top6", "rebaixamento"]].round(3).to_string(index=False))


FINAIS = {"Libertadores": "lib", "Sul-Americana": "sula", "Copa do Brasil": "cdb"}


def rating_estrangeiro(con, clube, R, H):
    """Rating de um clube de fora pelo que ele fez contra brasileiros nas copas desde 2025 (prior: média 1500, desvio 80)."""
    j = pd.read_sql("""SELECT mandante, visitante, mandante_gols gm, visitante_gols gv FROM outras_partidas
                       WHERE temporada >= 2025 AND mandante_gols IS NOT NULL AND ? IN (mandante, visitante)""", con, params=[clube])
    j = j[j.mandante.isin(R) | j.visitante.isin(R)]
    grade = np.arange(1300, 1900)
    lp = -0.5 * ((grade - 1500) / 80) ** 2
    for m, v, gm, gv in j.itertuples(index=False):
        s = 1.0 if gm > gv else 0.5 if gm == gv else 0.0
        if m == clube:
            e = 1 / (1 + 10 ** (-(grade + H - R[v]) / 400))
        else:
            e = 1 / (1 + 10 ** (-(R[m] + H - grade) / 400)); s = 1 - s
        lp += s * np.log(e) + (1 - s) * np.log(1 - e)
    return float(grade[lp.argmax()]), len(j)


def libertadores(pos, clubes, modelo, con, rng):
    """Vagas do Brasil na Libertadores do ano seguinte, simulando junto as finais das copas.

    Regra (regulamento 2026, pela imprensa): direto 1º-4º + campeão da Copa do Brasil + campeões brasileiros da
    Libertadores e da Sul-Americana; pré: 5º + vice da Copa do Brasil. Rebaixado não joga. Quem já tem vaga libera a
    sua para a tabela: as diretas descem para os mais bem colocados sem vaga e as duas da pré vêm logo depois.
    Os dois finalistas da Copa do Brasil já estão garantidos: o campeão na fase de grupos e o vice na pré
    (rebaixado fica de fora). Se algum deles também entra pela tabela, a vaga da tabela desce para o próximo.
    Final já jogada entra com o resultado real.
    """
    N, n = pos.shape
    ix = {c: i for i, c in enumerate(clubes)}
    R = dict(modelo["ratings_todos"]); R.update(modelo["ratings"])
    p = modelo["placar"]
    jogos = pd.read_sql("""SELECT competicao, data_hora_utc, mandante, visitante, mandante_gols, visitante_gols, espn_id FROM outras_partidas
                           WHERE competicao IN ('Libertadores', 'Sul-Americana', 'Copa do Brasil')
                             AND substr(data_hora_utc, 1, 4) = (SELECT MAX(substr(data_hora_utc, 1, 4)) FROM outras_partidas)
                           ORDER BY data_hora_utc""", con).groupby("competicao").tail(1)
    camp, vice, linhas = {}, {}, []
    for comp, data, a, b, ga, gb, eid in jogos.itertuples(index=False):
        if pd.notna(ga):  # final já jogada: resultado real (pênaltis pela marca de vencedor da ESPN)
            v = a if ga > gb else b if gb > ga else None
            if v is None:
                pasta = {"Libertadores": "conmebol.libertadores", "Sul-Americana": "conmebol.sudamericana", "Copa do Brasil": "bra.copa_do_brazil"}[comp]
                h = json.load(gzip.open(ROOT / "data" / "raw" / "espn_outras" / pasta / "summary" / f"{eid}.json.gz"))["header"]["competitions"][0]["competitors"]
                v = a if next(c for c in h if c.get("winner"))["homeAway"] == "home" else b
            camp[comp] = np.full(N, v, dtype=object); vice[comp] = np.full(N, b if v == a else a, dtype=object)
            linhas.append({"competicao": comp, "data": data[:10], "time_a": a, "time_b": b, "elo_a": None, "elo_b": None,
                           "p_a": 100.0 if v == a else 0.0, "p_empate_90": None, "estimado": f"{v} campeão ({int(ga)} a {int(gb)}{', nos pênaltis' if ga == gb else ''})"})
            continue
        ra, na = (R[a], None) if a in R else rating_estrangeiro(con, a, R, modelo["mando"])
        rb, nb = (R[b], None) if b in R else rating_estrangeiro(con, b, R, modelo["mando"])
        x = np.array([(ra - rb) / 400])  # campo neutro
        P = matriz_placar(np.exp(p["a_m"] + p["b_m"] * x), np.exp(p["a_v"] + p["b_v"] * x), p["theta"])[0]
        pa = np.tril(P, -1).sum() + 0.5 * np.trace(P)  # empate vai para os pênaltis: meio a meio
        ganha_a = rng.random(N) < pa
        camp[comp] = np.where(ganha_a, a, b); vice[comp] = np.where(ganha_a, b, a)
        linhas.append({"competicao": comp, "data": data[:10], "time_a": a, "time_b": b, "elo_a": round(ra), "elo_b": round(rb),
                       "p_a": round(100 * pa, 1), "p_empate_90": round(100 * np.trace(P), 1),
                       "estimado": ", ".join(f"{t} (Elo estimado por {k} jogos contra brasileiros)" for t, k in [(a, na), (b, nb)] if k is not None)})
    direta = np.zeros((N, n), bool); pre = np.zeros((N, n), bool)
    corte = np.zeros(N, int)
    ordem = pos.argsort(1)  # ordem[s, k] = índice do clube em (k+1)º
    for s in range(N):
        caiu = pos[s] > n - 4
        D, Pq, tab = [], [], []
        ok = lambda c: c in ix and not caiu[ix[c]]
        for comp in ("Libertadores", "Sul-Americana"):
            c = camp.get(comp, [None] * N)[s]
            if c is not None and ok(c) and c not in D:
                D.append(c)
        n_dir = 5 + len(D)
        cc, vv = camp.get("Copa do Brasil", [None] * N)[s], vice.get("Copa do Brasil", [None] * N)[s]
        if cc is not None and ok(cc) and cc not in D:
            D.append(cc)
        for i in ordem[s]:
            if len(D) >= n_dir:
                break
            if not caiu[i] and clubes[i] not in D:
                D.append(clubes[i]); tab.append(i)
        if vv is not None and ok(vv) and vv not in D:
            Pq.append(vv)
        for k, i in enumerate(ordem[s]):
            if len(Pq) >= 2:
                break
            if not caiu[i] and clubes[i] not in D and clubes[i] not in Pq:
                Pq.append(clubes[i]); tab.append(i)
        for c in D: direta[s, ix[c]] = True
        for c in Pq: pre[s, ix[c]] = True
        # até que posição da tabela chega a zona de classificação (contando só quem entrou pela tabela)
        corte[s] = pos[s, tab].max()
    vg = pd.DataFrame({"lib_direta": direta.mean(0), "lib_pre": pre.mean(0), "lib_total": (direta | pre).mean(0)}, index=clubes)
    for comp, k in FINAIS.items():
        if comp in camp:
            vg[f"campeao_{k}"] = [(camp[comp] == c).mean() for c in clubes]
    cortes = pd.Series(corte).value_counts(normalize=True).sort_index().rename_axis("ate_posicao").rename("prob").reset_index()
    return vg, pd.DataFrame(linhas), cortes, direta, pre, camp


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
