"""Previsão pré-jogo dos próximos jogos da temporada, com histórico para conferir depois.

- Sem escalação divulgada: Elo (scripts/elo.py).
- Com escalação divulgada (~1h antes): Elo + força da escalação (o único ganho em relatorios/experimentos.md).
- Mercado: odds da ESPN (DraftKings), quando houver.
Cada execução acrescenta as previsões em data/processed/previsoes_historico.csv; vale a última feita antes do apito.

Uso: .venv/bin/python scripts/prever.py   -> relatorios/previsoes_2026.md, tabela `previsoes` no banco
"""
import gzip
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import elo as E
import experimentos as X
from enriquecer import clube_espn
from rebaixado import PENALIDADE, ja_rebaixados

ROOT = Path(__file__).resolve().parent.parent
HIST = ROOT / "data" / "processed" / "previsoes_historico.csv"
FOCO = ["Palmeiras", "Flamengo", "Corinthians"]


def prob_mercado(pc: list) -> tuple:
    """Moneyline americana -> probabilidades sem a margem da casa."""
    if not pc:
        return (np.nan,) * 3
    o = pc[0]
    ml = [o.get("homeTeamOdds", {}).get("moneyLine"), (o.get("drawOdds") or {}).get("moneyLine"),
          o.get("awayTeamOdds", {}).get("moneyLine")]
    if any(v is None for v in ml):
        return (np.nan,) * 3
    dec = np.array([1 + v / 100 if v > 0 else 1 + 100 / -v for v in ml])
    p = 1 / dec
    return tuple(p / p.sum())


def proximos(temporada: int) -> pd.DataFrame:
    linhas = []
    for f in (ROOT / "data" / "raw" / "espn" / "summary").glob("*.json.gz"):
        d = json.load(gzip.open(f, "rt"))
        h, c = d["header"], d["header"]["competitions"][0]
        if (h.get("season") or {}).get("year") != temporada or c["status"]["type"].get("completed"):
            continue
        lado = {x["homeAway"]: x for x in c["competitors"]}
        tit = {r["homeAway"]: [p["athlete"]["id"] for p in r.get("roster", []) if p.get("starter")] for r in d.get("rosters", [])}
        pm = prob_mercado(d.get("pickcenter", []))
        linhas.append({"espn_id": h["id"], "data_hora_utc": c["date"], "adiado": c["status"]["type"]["name"] == "STATUS_POSTPONED",
                       "mandante": clube_espn(lado["home"]["team"]["displayName"], temporada),
                       "visitante": clube_espn(lado["away"]["team"]["displayName"], temporada),
                       "tit_m": tit.get("home", []), "tit_v": tit.get("away", []),
                       "mkt_casa": pm[0], "mkt_empate": pm[1], "mkt_fora": pm[2]})
    return pd.DataFrame(linhas).sort_values("data_hora_utc").reset_index(drop=True)


def indice_agora(con, clube: str, titulares_espn: list, janela: int = 10) -> float:
    """Índice de escalação para um jogo futuro: fatia de minutos dos titulares nos últimos `janela` jogos."""
    if len(titulares_espn) < 11:
        return np.nan
    e = pd.read_sql(f"""SELECT e.partida_id, e.jogador_id, e.minutos FROM escalacoes_espn e JOIN partidas p USING (partida_id)
                        WHERE e.clube = '{clube}' ORDER BY p.data DESC""", con)
    ult = e.partida_id.drop_duplicates().head(janela)
    m = e[e.partida_id.isin(ult)].groupby("jogador_id").minutos.sum() / (90 * len(ult))
    ids = pd.read_sql("SELECT jogador_id, espn_id FROM jogadores WHERE fonte = 'espn'", con)
    mapa = dict(zip(ids.espn_id.astype(str), ids.jogador_id))
    return float(sum(m.get(mapa.get(str(a)), 0) for a in titulares_espn))


def modelo_escalacao(con):
    """Coeficientes de Elo + escalação ajustados em 2013-2025 (mesma forma de experimentos.py)."""
    j = X.carregar(con)
    el = pd.read_sql("SELECT partida_id, elo_mandante, elo_visitante FROM elo", con)
    j = j.merge(el, on="partida_id")
    j = j[j.temporada.between(2013, 2025)].reset_index(drop=True)
    idx = X.indice_escalacao(con)
    jm = j[["partida_id", "mandante"]].merge(idx, left_on=["partida_id", "mandante"], right_on=["partida_id", "clube"], how="left").idx.values
    jv = j[["partida_id", "visitante"]].merge(idx, left_on=["partida_id", "visitante"], right_on=["partida_id", "clube"], how="left").idx.values
    ok = ~np.isnan(jm) & ~np.isnan(jv)
    x = ((j.elo_mandante - j.elo_visitante) / 400).values
    Xm = np.column_stack([np.ones(len(j)), x, jm - 10, jv - 10])[ok]
    Xv = np.column_stack([np.ones(len(j)), -x, jv - 10, jm - 10])[ok]
    gm, gv, res = j.gm.values[ok].astype(float), j.gv.values[ok].astype(float), j.res.values[ok]
    bm, bv = X.poisson_fit_X(Xm, gm), X.poisson_fit_X(Xv, gv)
    th = min(np.arange(0, 0.41, 0.02), key=lambda t: E.logloss(X.prever_X(Xm, Xv, bm, bv, t), res))
    return bm, bv, th


def main(temporada: int = 2026) -> None:
    con = sqlite3.connect(E.DB)
    modelo = json.loads((ROOT / "data" / "processed" / "modelo.json").read_text())
    R, p = modelo["ratings"], modelo["placar"]
    jogos = proximos(temporada)
    bm, bv, th = modelo_escalacao(con)

    caiu = ja_rebaixados(con, temporada)  # quem já caiu rende bem abaixo do Elo (scripts/rebaixado.py)
    x = np.array([(R[m] - R[v] - PENALIDADE * (m in caiu) + PENALIDADE * (v in caiu)) / 400 for m, v in zip(jogos.mandante, jogos.visitante)])
    P = E.prever(x, p)
    jogos["fonte"] = "Elo"
    jogos["idx_m"] = [indice_agora(con, c, t) for c, t in zip(jogos.mandante, jogos.tit_m)]
    jogos["idx_v"] = [indice_agora(con, c, t) for c, t in zip(jogos.visitante, jogos.tit_v)]
    com = jogos.idx_m.notna() & jogos.idx_v.notna()
    if com.any():
        Xm = np.column_stack([np.ones(com.sum()), x[com], jogos.idx_m[com] - 10, jogos.idx_v[com] - 10])
        Xv = np.column_stack([np.ones(com.sum()), -x[com], jogos.idx_v[com] - 10, jogos.idx_m[com] - 10])
        P[com.values] = X.prever_X(Xm, Xv, bm, bv, th)
        jogos.loc[com, "fonte"] = "Elo + escalação"
    jogos[["p_casa", "p_empate", "p_fora"]] = P
    jogos["previsto_em"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")

    cols = ["previsto_em", "espn_id", "data_hora_utc", "mandante", "visitante", "fonte", "p_casa", "p_empate", "p_fora",
            "mkt_casa", "mkt_empate", "mkt_fora"]
    novo = jogos[cols]
    hist = pd.concat([pd.read_csv(HIST, dtype={"espn_id": str}), novo]) if HIST.exists() else novo
    hist.round(4).to_csv(HIST, index=False)

    conferir = avaliar(con, hist)
    jogos[cols].to_sql("previsoes", con, if_exists="replace", index=False)
    relatorio(jogos, conferir, temporada)
    print(jogos[["data_hora_utc", "mandante", "visitante", "fonte", "p_casa", "p_empate", "p_fora", "mkt_casa"]].head(12).round(3).to_string(index=False))


def avaliar(con, hist: pd.DataFrame) -> pd.DataFrame:
    """Para jogos já encerrados: última previsão feita antes do apito x resultado; modelo e mercado."""
    h = hist[hist.previsto_em < hist.data_hora_utc].sort_values("previsto_em").drop_duplicates("espn_id", keep="last")
    r = pd.read_sql("SELECT espn_id, gols_mandante gm, gols_visitante gv FROM partidas WHERE status = 'finished' AND espn_id IS NOT NULL", con)
    r["espn_id"] = r.espn_id.astype(str)
    h = h.merge(r, on="espn_id")
    if h.empty:
        return h
    h["res"] = np.select([h.gm > h.gv, h.gm == h.gv], [0, 1], 2)
    h["ll_modelo"] = -np.log(h[["p_casa", "p_empate", "p_fora"]].values[np.arange(len(h)), h.res])
    h["ll_mercado"] = -np.log(h[["mkt_casa", "mkt_empate", "mkt_fora"]].values[np.arange(len(h)), h.res])
    return h


def relatorio(jogos, conf, temporada):
    def pct(v):
        return "–" if pd.isna(v) else f"{v:.0%}"
    t = jogos.copy()
    t["quando (UTC)"] = np.where(t.adiado, "adiado, sem data", t.data_hora_utc.str[:16].str.replace("T", " "))
    t = t.sort_values(["adiado", "data_hora_utc"])
    t["jogo"] = t.mandante + " × " + t.visitante
    t["modelo (casa/empate/fora)"] = [f"{pct(a)} / {pct(b)} / {pct(c)}" for a, b, c in zip(t.p_casa, t.p_empate, t.p_fora)]
    t["mercado"] = [f"{pct(a)} / {pct(b)} / {pct(c)}" for a, b, c in zip(t.mkt_casa, t.mkt_empate, t.mkt_fora)]
    foco = t[t.mandante.isin(FOCO) | t.visitante.isin(FOCO)]
    cols = ["quando (UTC)", "jogo", "fonte", "modelo (casa/empate/fora)", "mercado"]
    if len(conf):
        aval = (f"{len(conf)} jogos conferidos. Log loss do modelo {conf.ll_modelo.mean():.3f}"
                + (f"; mercado {conf.ll_mercado.mean():.3f} nos {conf.ll_mercado.notna().sum()} jogos com odds." if conf.ll_mercado.notna().any() else "."))
    else:
        aval = "Nenhum jogo previsto já terminou. A conferência aparece aqui a partir da próxima rodada."
    (ROOT / "relatorios" / f"previsoes_{temporada}.md").write_text(f"""# Previsões pré-jogo, {temporada}

Gerado por `scripts/prever.py` em {jogos.previsto_em.iloc[0]}. Sem escalação: Elo. Com escalação divulgada (~1h antes): Elo + força da escalação.
Mercado: odds da DraftKings via ESPN, sem a margem da casa (aparecem 1 a 2 dias antes).

## Jogos de Palmeiras, Flamengo e Corinthians

{foco[cols].to_markdown(index=False)}

## Todos os próximos jogos

{t[cols].to_markdown(index=False)}

## Conferência

{aval}
""")


if __name__ == "__main__":
    main()
