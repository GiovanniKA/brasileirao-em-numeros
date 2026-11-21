"""Elo v2: todas as competições, peso por competição, margem com contexto, mando por clube e estádio.

Segue docs/decisoes-do-modelo.md. Um só motor (`rodar`) com chaves para cada ideia, para testar uma a uma
na mesma régua (log loss nos jogos da Série A 2016-2025, camada de placar ajustada só com o passado).

Peças:
- Pool único: Série A, Série B, Copa do Brasil, Libertadores, Sul-Americana, estaduais e Copa do Nordeste.
  Cada jogo mexe no rating com K x peso da competição. Clube que nunca jogou A/B (pequenos, estrangeiros)
  entra com `novo_fora`.
- Virada de temporada: cada clube da A regride para a média da A, cada um da B para a média da B.
- Margem com contexto: gol que empata ou vira vale 1; que amplia para 2 vale `w_amplia`; com o jogo já
  decidido (diferença >= 2) vale `w_decidido`. Expulsão: o resultado vale menos para quem jogou com
  um a mais por mais tempo (`lambda_vermelho`).
- Mando: vantagem da liga medida nas 2 temporadas anteriores + desvio próprio de cada clube, aprendido jogo a
  jogo (`k_mando`), + fator de estádio (`f_estadio`) quando o mandante não joga no estádio de costume.
- Elo de momento: mesmo motor com K maior (`K_momento`), guardado à parte.

Uso: .venv/bin/python scripts/elo2.py   -> relatorios/elo2.md, data/processed/elo2.json
"""
import gzip
import itertools
import json
import math
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

import elo as E
from enriquecer import clube_espn

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
TESTE = range(2016, 2026)
AJUSTE = range(2012, 2016)


# ------------------------------------------------------------------ dados
def contexto(ev: pd.DataFrame, chave: str, casa: dict) -> dict:
    """Por jogo: (gols ponderados mandante, gols ponderados visitante, vantagem numérica do mandante em fração do jogo).
    Pesos guardados por categoria de gol, para o motor combinar com os parâmetros."""
    ev = ev[~ev.penalti_disputa.fillna(False).astype(bool)].sort_values([chave, "tempo", "minuto", "acrescimo"])
    out = {}
    for jid, g in ev.groupby(chave):
        mand = casa.get(jid)
        if mand is None:
            continue
        cat = {"m": [0, 0, 0], "v": [0, 0, 0]}  # [empata/vira, amplia para 2, jogo decidido]
        pm = pv = 0
        verm_m, verm_v = [], []
        for t, clube, mi, gol in zip(g.tipo, g.time, g.minuto.fillna(45), g.gol.fillna(False)):
            lado = "m" if clube == mand else "v"
            if gol:
                d = (pm - pv) if lado == "m" else (pv - pm)  # diferença antes do gol, do ponto de vista de quem marcou
                k = 0 if d in (-1, 0) else 1 if d == 1 else 2
                cat[lado][k] += 1
                if lado == "m":
                    pm += 1
                else:
                    pv += 1
            elif t == "red-card":
                (verm_m if lado == "m" else verm_v).append(min(mi, 90))
        # fração do jogo em que o mandante teve um a mais (ou a menos), pelo primeiro vermelho de cada lado
        vm, vv = (min(verm_m) if verm_m else 90), (min(verm_v) if verm_v else 90)
        # >0: o mandante passou essa fração do jogo com um a mais (visitante expulso antes); <0: o contrário
        vantagem = (vm - vv) / 90
        out[jid] = (cat["m"], cat["v"], vantagem)
    return out


def carregar(con) -> pd.DataFrame:
    """Todos os jogos encerrados, em ordem, com competição, estádio e contexto de eventos."""
    a = pd.read_parquet(PROC / "espn_partidas.parquet").assign(competicao="Série A")
    o = pd.read_parquet(PROC / "outras_partidas.parquet")
    j = pd.concat([a, o], ignore_index=True)
    j = j[j.encerrado.fillna(False).astype(bool)].dropna(subset=["mandante_gols", "visitante_gols"])
    j["mandante"] = [clube_espn(n, t) for n, t in zip(j.mandante_nome, j.temporada)]
    j["visitante"] = [clube_espn(n, t) for n, t in zip(j.visitante_nome, j.temporada)]
    j["data"] = j.data_hora_utc.str[:16]
    j = j.rename(columns={"mandante_gols": "gm", "visitante_gols": "gv"})
    # 2003-2005 (antes da ESPN) vêm da base antiga, sem estádio nem eventos
    v = pd.read_sql("""SELECT temporada, data, mandante, visitante, gols_mandante AS gm, gols_visitante AS gv
                       FROM partidas WHERE temporada < 2006 AND (status IS NULL OR status = 'finished')""", con)
    v = v.assign(competicao="Série A", espn_id=None, estadio_id=None, data=v.data + "T21:00")
    j = pd.concat([v, j[["temporada", "data", "mandante", "visitante", "gm", "gv", "competicao", "espn_id", "estadio_id"]]],
                  ignore_index=True)
    j[["gm", "gv"]] = j[["gm", "gv"]].astype(int)
    j = j.sort_values(["data", "competicao"]).reset_index(drop=True)
    j["res"] = np.select([j.gm > j.gv, j.gm == j.gv], [0, 1], 2)

    # contexto dos eventos (gols e expulsões) por espn_id
    ev = pd.concat([pd.read_parquet(PROC / "espn_eventos.parquet"), pd.read_parquet(PROC / "outras_eventos.parquet")])
    pa = pd.concat([pd.read_parquet(PROC / "espn_partidas.parquet"), pd.read_parquet(PROC / "outras_partidas.parquet")])
    casa = dict(zip(pa.espn_id, pa.mandante_espn_id))
    ev = ev.rename(columns={"clube_espn_id": "time"})
    ctx = contexto(ev, "espn_id", casa)
    j["ctx"] = j.espn_id.map(ctx)

    # divisões por temporada
    div = {}
    for (t, comp), g in j.groupby(["temporada", "competicao"]):
        if comp in ("Série A", "Série B"):
            for c in set(g.mandante) | set(g.visitante):
                div.setdefault((t, c), "A" if comp == "Série A" else "B")
    j.attrs["div"] = div
    # odds (régua) nos jogos da Série A
    od = pd.read_sql("""SELECT p.espn_id, o.AvgCH, o.AvgCD, o.AvgCA FROM odds o JOIN partidas p USING (partida_id)""", con)
    od["espn_id"] = od.espn_id.astype(str)
    j = j.merge(od, on="espn_id", how="left")
    j.attrs["div"] = div  # o merge descarta attrs
    return j


# ------------------------------------------------------------------ motor
PADRAO = dict(K=8, reg=0.33, novo_A=-30, novo_B=-30, novo_fora=-200, H=97, H_var=False,
              pesos={"Série A": 1.0, "Série B": 0.0, "Copa do Brasil": 0.0, "Libertadores": 0.0, "Sul-Americana": 0.0,
                     "Paulista": 0.0, "Carioca": 0.0, "Gaúcho": 0.0, "Mineiro": 0.0, "Copa do Nordeste": 0.0},
              contexto=False, w_amplia=0.5, w_decidido=0.25, lambda_vermelho=0.0,
              k_mando=0.0, f_estadio=1.0)


def mult_continuo(m: float) -> float:
    """Mesmo multiplicador de margem do Elo atual, para margens fracionárias."""
    m = abs(m)
    return 1.0 if m <= 1 else 1 + 0.5 * (m - 1) if m <= 2 else (11 + m) / 8


def rodar(j: pd.DataFrame, **kw):
    """Roda o Elo em ordem cronológica. Devolve rating pré-jogo do mandante e do visitante, o mando usado em cada jogo
    e o estado final (ratings, mando dos clubes)."""
    p = {**PADRAO, **kw}
    pesos = {**PADRAO["pesos"], **kw.get("pesos", {})}
    div = j.attrs["div"]
    R, ha, casa_cont = {}, defaultdict(float), defaultdict(Counter)
    t_atual = None
    Hliga = {}
    res_casa = defaultdict(list)  # aproveitamento do mandante na Série A por temporada, para o mando variável
    n = len(j)
    rm_out, rv_out, h_out = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    cols = zip(j.temporada, j.mandante, j.visitante, j.gm, j.gv, j.competicao, j.estadio_id, j.ctx)
    for i, (t, m, v, gm, gv, comp, est, ctx) in enumerate(cols):
        w = pesos.get(comp, 0.0)
        if t != t_atual and comp == "Série A":  # virada de temporada no primeiro jogo da Série A do ano
            for d, novo in (("A", p["novo_A"]), ("B", p["novo_B"])):
                cl = [c for (tt, c), dd in div.items() if tt == t and dd == d]
                ja = [R[c] for c in cl if c in R]
                media = np.mean(ja) if ja else 1500.0 if d == "A" else 1400.0
                for c in cl:
                    R[c] = media + (R[c] - media) * (1 - p["reg"]) if c in R else media + novo
            if p["H_var"]:
                r = res_casa[t - 1] + res_casa[t - 2]
                if len(r) > 300:
                    e = np.mean(r)
                    Hliga[t] = 400 * math.log10(e / (1 - e))
            t_atual = t
        if w == 0 and comp != "Série A":
            continue
        for c in (m, v):
            if c not in R:
                d = div.get((t, c))
                R[c] = 1500 + (p["novo_A"] if d == "A" else p["novo_B"] - 100 if d == "B" else p["novo_fora"])
        H = Hliga.get(t, p["H"]) if p["H_var"] else p["H"]
        # estádio: o mandante joga onde costuma jogar?
        f = 1.0
        if est is not None and isinstance(est, str) and casa_cont[m]:
            costume = casa_cont[m].most_common(1)[0][0]
            if est != costume:
                f = p["f_estadio"]
        h = (H + ha[m]) * f
        rm, rv = R[m], R[v]
        rm_out[i], rv_out[i], h_out[i] = rm, rv, h
        e = 1 / (1 + 10 ** (-(rm + h - rv) / 400))
        s = 1.0 if gm > gv else 0.5 if gm == gv else 0.0
        if comp == "Série A":
            res_casa[t].append(s)
        margem = gm - gv
        kmult = 1.0
        if p["contexto"] and isinstance(ctx, tuple):
            cm, cv, vant = ctx
            margem = (cm[0] + p["w_amplia"] * cm[1] + p["w_decidido"] * cm[2]) - (cv[0] + p["w_amplia"] * cv[1] + p["w_decidido"] * cv[2])
            # quem venceu com um a mais por mais tempo ganha menos crédito (e quem perdeu com um a menos perde menos)
            if (s - e) * vant > 0:
                kmult = max(0.0, 1 - p["lambda_vermelho"] * abs(vant))
        dlt = p["K"] * w * mult_continuo(margem) * kmult * (s - e)
        R[m], R[v] = rm + dlt, rv - dlt
        if p["k_mando"]:
            ha[m] += p["k_mando"] * w * (s - e)
        if est is not None and isinstance(est, str):
            casa_cont[m][est] += 1
    return rm_out, rv_out, h_out, {"R": R, "ha": dict(ha), "Hliga": Hliga}


# ------------------------------------------------------------------ régua
def avaliar(j, rm, rv, h, anos, com_h=True):
    """Log loss walk-forward nos jogos da Série A dos anos dados (camada de placar com temporadas anteriores)."""
    a = (j.competicao == "Série A").values & ~np.isnan(rm)
    x = ((rm + (h if com_h else 0) - rv) / 400)
    P = np.full((len(j), 3), np.nan)
    for t in anos:
        tr = a & (j.temporada >= 2006).values & (j.temporada < t).values
        te = a & (j.temporada == t).values
        pr = E.ajustar_placar(x[tr], j.gm.values[tr], j.gv.values[tr], j.res.values[tr])
        P[te] = E.prever(x[te], pr)
    m = a & j.temporada.isin(anos).values
    return E.logloss(P[m], j.res.values[m]), P


def main():
    con = sqlite3.connect(E.DB)
    j = carregar(con)
    print(j.competicao.value_counts().to_dict())
    log, etapas = [], []
    a_te = (j.competicao == "Série A").values & j.temporada.isin(TESTE).values
    r = j.res.values

    def registra(nome, params, nota=""):
        rm, rv, h, _ = rodar(j, **params)
        aj, _ = avaliar(j, rm, rv, h, AJUSTE)
        te, P = avaliar(j, rm, rv, h, TESTE)
        etapas.append({"etapa": nome, "ajuste 2012–15": aj, "teste 2016–25": te, "nota": nota, "P": P, "params": params})
        print(f"{nome:55} ajuste {aj:.4f}  teste {te:.4f}  {nota}", flush=True)
        return aj

    def busca(base, grade: dict, nome):
        """Escolhe, em 2012-2015, a melhor combinação da grade a partir de `base`."""
        melhor, mp = None, None
        chaves = list(grade)
        for vals in itertools.product(*grade.values()):
            prm = {**base, **dict(zip(chaves, vals))}
            if "pesos" in base or any(k.startswith("peso_") for k in chaves):
                pesos = {**base.get("pesos", {})}
                for k, vv in zip(chaves, vals):
                    if k.startswith("peso_"):
                        for comp in GRUPOS[k]:
                            pesos[comp] = vv
                prm = {kk: vv for kk, vv in prm.items() if not kk.startswith("peso_")} | {"pesos": pesos}
            rm, rv, h, _ = rodar(j, **prm)
            ll, _ = avaliar(j, rm, rv, h, AJUSTE)
            if melhor is None or ll < melhor:
                melhor, mp = ll, prm
        log.append(f"{nome}: escolhido {json.dumps({k: v for k, v in mp.items() if k in grade or k == 'pesos'}, ensure_ascii=False)} (ajuste {melhor:.4f})")
        return mp

    # 0. Elo atual (só Série A, como publicado)
    base = dict(PADRAO)
    registra("0. Elo atual (só Série A)", base)
    # 1. literatura: World Football Elo / FiveThirtyEight (K=20, mando 100, sem regressão alta)
    lit = {**base, "K": 20, "H": 100, "reg": 0.2}
    registra("1. Valores da literatura (K=20, mando 100, regressão 20%)", lit)
    # 2. pool A + B: clube promovido traz a força da B
    p2 = busca({**base, "pesos": {**PADRAO["pesos"], "Série B": 1.0}}, {"K": [6, 8, 12], "reg": [0.2, 0.33], "novo_B": [-60, -30, 0]}, "A+B")
    registra("2. Série A + Série B num só Elo", p2)
    # 3. peso por competição, aprendido
    p3 = busca(p2, {"peso_copa": [0, 0.5, 1.0], "peso_int": [0, 0.5, 1.0], "peso_est": [0, 0.25, 0.5]}, "peso por competição")
    registra("3. + copas, internacionais e estaduais com peso", p3)
    # 4. margem com contexto
    p4 = busca({**p3, "contexto": True}, {"w_amplia": [0.5, 0.75, 1.0], "w_decidido": [0.0, 0.25, 0.5], "lambda_vermelho": [0, 0.5, 1.0]},
               "margem com contexto")
    registra("4. + margem com contexto (gols decisivos, expulsões)", p4)
    # 5. mando: liga por ano + clube + estádio
    p5 = busca({**p4, "H_var": True}, {"k_mando": [0, 0.5, 1.0, 2.0], "f_estadio": [0.5, 0.75, 1.0]}, "mando")
    registra("5. + mando da liga por ano, por clube e por estádio", p5)

    best = min(etapas, key=lambda e: e["ajuste 2012–15"])
    tab = pd.DataFrame([{k: v for k, v in e.items() if k not in ("P", "params")} for e in etapas])
    tab["vence a etapa 0 em"] = [sum(E.logloss(e["P"][a_te & (j.temporada == t).values], r[a_te & (j.temporada == t).values])
                                     < E.logloss(etapas[0]["P"][a_te & (j.temporada == t).values], r[a_te & (j.temporada == t).values])
                                     for t in TESTE) for e in etapas]
    im = 1 / j[["AvgCH", "AvgCD", "AvgCA"]].values
    M = im / im.sum(1, keepdims=True)
    ok = a_te & ~np.isnan(M).any(1)
    mercado = E.logloss(M[ok], r[ok])
    print(tab.round(4).to_string(index=False), f"\nmercado {mercado:.4f}")
    json.dump({"params": {k: v for k, v in p5.items()}, "etapas": tab.round(4).to_dict("records"), "log": log, "mercado": mercado},
              open(PROC / "elo2.json", "w"), ensure_ascii=False, indent=1, default=str)
    return j, etapas


GRUPOS = {"peso_copa": ["Copa do Brasil", "Copa do Nordeste"], "peso_int": ["Libertadores", "Sul-Americana"],
          "peso_est": ["Paulista", "Carioca", "Gaúcho", "Mineiro"]}

if __name__ == "__main__":
    main()
