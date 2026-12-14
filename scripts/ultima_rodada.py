"""Simulação final da última rodada, com reforços de confiança.

Na última rodada os jogos são simultâneos: a força dos times não muda entre eles, então cada jogo é sorteado de forma
independente pela camada de placar do Elo v2 (mesma de scripts/simular.py, com a penalidade de quem já caiu).
- 200.000 cenários: margem de erro de sorteio abaixo de 0,1 ponto percentual.
- Vagas da Libertadores com a regra completa (finais das copas), pela função de scripts/simular.py.
- Sensibilidade: o mesmo cálculo sem a penalidade de rebaixado, com mando de campo menor/maior e com as chances de
  vitória, empate e derrota do mercado de apostas no lugar das do modelo (onde houver odds).
- Cenários exatos: para cada briga ainda aberta, todas as combinações de resultado (vitória, empate, derrota) dos
  jogos de quem está nela, com a chance de cada combinação e o que acontece com cada clube.

    .venv/bin/python scripts/ultima_rodada.py   ->  relatorios/ultima_rodada.md e data/processed/painel/ultima_*.csv
"""
import itertools
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from elo import MAXG, matriz_placar  # noqa: E402
from rebaixado import PENALIDADE, ja_rebaixados  # noqa: E402
from simular import libertadores  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
N = 200_000        # versão principal
N_SENS = 50_000    # versões de sensibilidade


def dados(con, temporada):
    m = json.loads((ROOT / "data" / "processed" / "modelo2.json").read_text())
    tab = pd.read_sql(f"SELECT clube, pontos, vitorias, saldo, gols_pro, jogos FROM classificacao WHERE temporada = {temporada}", con)
    jogos = pd.read_sql(f"SELECT espn_id, rodada, data, mandante, visitante FROM partidas WHERE temporada = {temporada} AND status = 'notstarted' ORDER BY data", con)
    return m, tab, jogos


def matrizes(m, jogos, caiu, mando=None, pena=PENALIDADE):
    R, p, H = m["ratings"], m["placar"], m["mando"] if mando is None else mando
    x = np.array([(R[a] + H - R[b] - pena * (a in caiu) + pena * (b in caiu)) / 400 for a, b in zip(jogos.mandante, jogos.visitante)])
    return matriz_placar(np.exp(p["a_m"] + p["b_m"] * x), np.exp(p["a_v"] + p["b_v"] * x), p["theta"])


def para_mercado(P, mkt):
    """Reescala a matriz de placar de cada jogo para bater com as chances 1X2 do mercado (quando houver)."""
    P = P.copy()
    k = np.arange(MAXG + 1)
    casa, emp = k[:, None] > k[None, :], k[:, None] == k[None, :]
    for g, (pc, pe, pf) in enumerate(mkt):
        if np.isnan(pc):
            continue
        for mask, alvo in ((casa, pc), (emp, pe), (~casa & ~emp, pf)):
            P[g][mask] *= alvo / P[g][mask].sum()
    return P


def sortear(P, rng, N):
    """Placar de cada jogo em cada cenário: (N, jogos) de gols do mandante e do visitante."""
    G = P.shape[0]
    gm = np.empty((N, G), np.int8); gv = np.empty((N, G), np.int8)
    for g in range(G):
        cdf = P[g].ravel().cumsum(); cdf /= cdf[-1]
        k = np.searchsorted(cdf, rng.random(N))
        gm[:, g], gv[:, g] = k // (MAXG + 1), k % (MAXG + 1)
    return gm, gv


def classificar(tab, jogos, gm, gv):
    N = len(gm)
    clubes = list(tab.clube); ix = {c: i for i, c in enumerate(clubes)}; n = len(clubes)
    pts = np.tile(tab.pontos.values, (N, 1)).astype(float); vit = np.tile(tab.vitorias.values, (N, 1)).astype(float)
    sal = np.tile(tab.saldo.values, (N, 1)).astype(float); gp = np.tile(tab.gols_pro.values, (N, 1)).astype(float)
    for g, (a, b) in enumerate(zip(jogos.mandante, jogos.visitante)):
        a, b = ix[a], ix[b]; x, y = gm[:, g], gv[:, g]
        pts[:, a] += np.where(x > y, 3, x == y); pts[:, b] += np.where(y > x, 3, x == y)
        vit[:, a] += x > y; vit[:, b] += y > x; sal[:, a] += x - y; sal[:, b] += y - x; gp[:, a] += x; gp[:, b] += y
    chave = pts * 1e9 + vit * 1e6 + (sal + 500) * 1e3 + gp
    return (-chave).argsort(1).argsort(1) + 1, clubes, n


def chances(con, m, tab, jogos, P, rng, N=N):
    gm, gv = sortear(P, rng, N)
    pos, clubes, n = classificar(tab, jogos, gm, gv)
    vg, finais, cortes, direta, pre, camp = libertadores(pos, clubes, m, con, rng)
    r = pd.DataFrame({"clube": clubes, "titulo": (pos == 1).mean(0), "g4": (pos <= 4).mean(0), "lib": (direta | pre).mean(0),
                      "lib_direta": direta.mean(0), "cai": (pos > n - 4).mean(0), "pos_media": pos.mean(0)})
    return r, gm, gv, pos, direta | pre


def cenarios_exatos(tab, jogos, gm, gv, pos, lib, n):
    """Para cada briga aberta, as combinações de resultado dos jogos de quem está nela."""
    clubes = list(tab.clube); ix = {c: i for i, c in enumerate(clubes)}
    res = np.where(gm > gv, 0, np.where(gm == gv, 1, 2))  # 0 mandante vence, 1 empate, 2 visitante vence
    saidas = []
    for nome, alvo in (("rebaixamento", pos > n - 4), ("Libertadores", lib), ("título", pos == 1)):
        p = alvo.mean(0); abertos = [clubes[i] for i in range(n) if 0.001 < p[i] < 0.999]
        if not abertos:
            continue
        gs = [g for g, (a, b) in enumerate(zip(jogos.mandante, jogos.visitante)) if a in abertos or b in abertos]
        if len(gs) > 8:  # 3^8 = 6.561 combinações no máximo
            gs = sorted(gs, key=lambda g: -max(p[ix[jogos.mandante[g]]] * (1 - p[ix[jogos.mandante[g]]]), p[ix[jogos.visitante[g]]] * (1 - p[ix[jogos.visitante[g]]])))[:8]
        codigo = (res[:, gs] * (3 ** np.arange(len(gs)))).sum(1)
        df = pd.DataFrame({"cod": codigo})
        for c in abertos:
            df[c] = alvo[:, ix[c]]
        g = df.groupby("cod").agg(["mean", "size"])
        for cod, linha in g.iterrows():
            comb = [(cod // 3 ** k) % 3 for k in range(len(gs))]
            txt = "; ".join(f"{jogos.mandante[x]} {'vence' if r == 0 else 'empata com' if r == 1 else 'perde para'} {jogos.visitante[x]}" for x, r in zip(gs, comb))
            prob = linha[(abertos[0], "size")] / len(gm)
            saidas.append({"briga": nome, "combinacao": txt, "chance": prob,
                           **{f"{c}": round(float(linha[(c, "mean")]), 4) for c in abertos}})
    return pd.DataFrame(saidas)


def combinar(P, mk):
    """Média das chances 1X2 do modelo e do mercado; os placares seguem o modelo dentro de cada resultado."""
    k = np.arange(MAXG + 1); casa, emp = k[:, None] > k[None, :], k[:, None] == k[None, :]
    mod = np.stack([P[:, casa].sum(1), P[:, emp].sum(1), P[:, ~casa & ~emp].sum(1)], 1)
    alvo = np.where(np.isnan(mk), mod, (mod + np.nan_to_num(mk)) / 2)
    return para_mercado(P, alvo)


def main(temporada=2026):
    con = sqlite3.connect(ROOT / "data" / "brasileirao.db")
    m, tab, jogos = dados(con, temporada)
    if jogos.empty or jogos.rodada.nunique() > 1:
        print("ultima_rodada: temporada encerrada" if jogos.empty else "ultima_rodada: falta mais de uma rodada; a conta de jogos simultâneos não vale ainda")
        return None
    caiu = ja_rebaixados(con, temporada)
    rng = np.random.default_rng(2026)
    P = matrizes(m, jogos, caiu)
    prev = pd.read_sql("SELECT espn_id, mkt_casa, mkt_empate, mkt_fora FROM previsoes", con) if "previsoes" in pd.read_sql("SELECT name FROM sqlite_master", con).name.values else pd.DataFrame(columns=["espn_id"])
    prev["espn_id"] = prev.espn_id.astype(str)
    mk = jogos.assign(espn_id=jogos.espn_id.astype(str)).merge(prev, on="espn_id", how="left")[["mkt_casa", "mkt_empate", "mkt_fora"]].astype(float).values
    mk = mk / 100 if np.nanmax(mk) > 1 else mk  # o banco guarda fração; o CSV do painel, porcentagem
    # versão principal: média do modelo com o mercado (nas últimas rodadas o mercado previu melhor; juntos costumam acertar mais)
    Pc = combinar(P, mk)
    base, gm, gv, pos, lib = chances(con, m, tab, jogos, Pc, rng)
    sens = {"Combinado (principal)": base}
    for nome, Px in (("Só o modelo", P), ("Só o mercado", para_mercado(P, mk)), ("Modelo sem penalidade de rebaixado", matrizes(m, jogos, caiu, pena=0)),
                     ("Modelo com mando 60", matrizes(m, jogos, caiu, mando=60)), ("Modelo com mando 130", matrizes(m, jogos, caiu, mando=130))):
        sens[nome] = chances(con, m, tab, jogos, Px, np.random.default_rng(7), N_SENS)[0]
    n = len(tab)
    exatos = cenarios_exatos(tab, jogos, gm, gv, pos, lib, n)
    out = ROOT / "data" / "processed" / "painel"
    base.round(5).to_csv(out / "ultima_chances.csv", index=False)
    pd.concat([d.assign(versao=k) for k, d in sens.items()]).round(5).to_csv(out / "ultima_sensibilidade.csv", index=False)
    exatos.to_csv(out / "ultima_cenarios.csv", index=False)
    jogos1x2 = pd.DataFrame({"mandante": jogos.mandante, "visitante": jogos.visitante, "data": jogos.data,
                             "casa": np.tril(P, -1).sum((1, 2)), "empate": np.trace(P, axis1=1, axis2=2), "fora": np.triu(P, 1).sum((1, 2)),
                             "comb_casa": np.tril(Pc, -1).sum((1, 2)), "comb_empate": np.trace(Pc, axis1=1, axis2=2), "comb_fora": np.triu(Pc, 1).sum((1, 2)),
                             "mkt_casa": mk[:, 0], "mkt_empate": mk[:, 1], "mkt_fora": mk[:, 2]})
    jogos1x2.round(4).to_csv(out / "ultima_jogos.csv", index=False)
    return base, sens, exatos, jogos1x2, caiu


if __name__ == "__main__":
    saida = main()
    if saida is None:
        raise SystemExit(0)
    b, s, e, j, c = saida
    pd.set_option("display.width", 220)
    print("já rebaixados:", c)
    print(j.round(3).to_string(index=False))
    print(b.round(4).to_string(index=False))
    t = pd.DataFrame({k: d.set_index("clube")[["titulo", "lib", "cai"]].stack() for k, d in s.items()})
    print(t[(t.max(axis=1) > 0.001) & (t.min(axis=1) < 0.999)].round(3).to_string())
    print(e.sort_values(["briga", "chance"], ascending=[True, False]).groupby("briga").head(12).to_string(index=False))
