"""Transforma o bruto da ESPN (data/raw/espn) em tabelas parquet em data/processed/.

Saídas (uma linha por):
    espn_partidas      jogo
    espn_estat_clube   clube por jogo (posse, passes certos, cruzamentos, desarmes...)
    espn_escalacoes    atleta por jogo (titular, entrou/saiu, gols, assist., chutes, faltas...)
    espn_eventos       lance (gol, cartão, substituição, VAR...) com minuto e atletas
    espn_atletas       atleta (nascimento, nacionalidade, posição, altura, peso)
"""
import gzip
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "espn"
OUT = ROOT / "data" / "processed"


def ler(p: Path) -> dict:
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return json.load(f)


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def sim(v):
    """subbedIn/Out vem como bool ou como {'didSub': bool}, conforme a competição."""
    return v.get("didSub") if isinstance(v, dict) else v


def minuto(clock: str | None) -> tuple[int | None, int | None]:
    """"45'+2'" -> (45, 2); "90'" -> (90, 0)."""
    m = re.match(r"(\d+)'?(?:\s*\+\s*(\d+))?", clock or "")
    return (int(m[1]), int(m[2] or 0)) if m else (None, None)


def jogo(d: dict):
    h = d["header"]
    c = h["competitions"][0]
    eid = h["id"]
    lados = {x["homeAway"]: x for x in c["competitors"]}
    gi = d.get("gameInfo", {})
    oficiais = gi.get("officials") or []
    partida = {
        "espn_id": eid,
        "temporada": (h.get("season") or {}).get("year"),
        "data_hora_utc": c.get("date"),
        "status": c["status"]["type"]["name"],
        "encerrado": c["status"]["type"].get("completed"),
        "estadio_id": (gi.get("venue") or {}).get("id"),
        "estadio": (gi.get("venue") or {}).get("fullName"),
        "cidade": ((gi.get("venue") or {}).get("address") or {}).get("city"),
        "publico": gi.get("attendance") or None,
        "arbitro": oficiais[0].get("displayName") if oficiais else None,
    }
    for lado, pre in [("home", "mandante"), ("away", "visitante")]:
        x = lados.get(lado, {})
        ls = [num(s.get("displayValue")) for s in x.get("linescores", [])]
        partida |= {
            f"{pre}_espn_id": x.get("id"),
            f"{pre}_nome": x.get("team", {}).get("displayName"),
            f"{pre}_gols": num(x.get("score")),
            f"{pre}_gols_1t": ls[0] if ls else None,
        }

    estat = []
    for t in d.get("boxscore", {}).get("teams", []):
        linha = {"espn_id": eid, "clube_espn_id": t["team"]["id"], "mando": t.get("homeAway")}
        linha |= {s["name"]: num(s.get("displayValue")) for s in t.get("statistics", [])}
        estat.append(linha)

    escal = []
    for r in d.get("rosters", []):
        for p in r.get("roster", []):
            if not p.get("athlete", {}).get("id"):  # há escalações com atleta sem ID
                continue
            linha = {
                "espn_id": eid, "clube_espn_id": r["team"]["id"], "formacao": r.get("formation"),
                "atleta_espn_id": p["athlete"]["id"], "atleta": p["athlete"].get("displayName"),
                "camisa": p.get("jersey"), "titular": p.get("starter"),
                "posicao": (p.get("position") or {}).get("abbreviation"),
                "posicao_no_esquema": p.get("formationPlace"),
                "entrou": sim(p.get("subbedIn")), "saiu": sim(p.get("subbedOut")),
            }
            linha |= {s["name"]: s.get("value") for s in p.get("stats", [])}
            escal.append(linha)

    eventos = []
    for k in d.get("keyEvents", []):
        tipo = (k.get("type") or {}).get("type")
        if tipo in {"kickoff", "halftime", "end-regular-time", "end-match", "start-2nd-half",
                    "start-delay", "end-delay"}:
            continue
        mi, acr = minuto((k.get("clock") or {}).get("displayValue"))
        part = [x["athlete"]["id"] for x in k.get("participants", [])]
        eventos.append({
            "espn_id": eid, "evento_id": k.get("id"), "tipo": tipo,
            "tempo": (k.get("period") or {}).get("number"), "minuto": mi, "acrescimo": acr,
            "clube_espn_id": (k.get("team") or {}).get("id"),
            "atleta1_espn_id": part[0] if part else None,
            "atleta2_espn_id": part[1] if len(part) > 1 else None,  # assistência / quem saiu
            "gol": k.get("scoringPlay"), "penalti_disputa": k.get("shootout"),
            "x": k.get("fieldPositionX"), "y": k.get("fieldPositionY"),
            "texto": k.get("text"),
        })
    return partida, estat, escal, eventos


def atleta(d: dict) -> dict:
    return {
        "atleta_espn_id": d.get("id"),
        "nome": d.get("displayName"), "nome_completo": d.get("fullName"),
        "nascimento": (d.get("dateOfBirth") or "")[:10] or None,
        "nacionalidade": d.get("citizenship"),
        "local_nascimento": ", ".join(v for v in (d.get("birthPlace") or {}).values() if v) or None,
        "posicao": (d.get("position") or {}).get("displayName"),
        "altura_pol": d.get("height"), "peso_lb": d.get("weight"),
    }


def processar(arquivos):
    """Lê summaries da ESPN e devolve (partidas, estat_clube, escalacoes, eventos) já limpos."""
    P, E, L, V = [], [], [], []
    for p in arquivos:
        a, b, c, d = jogo(ler(p))
        P.append(a); E += b; L += c; V += d
    p = pd.DataFrame(P)
    e = pd.DataFrame(E)
    # Antes de ~2014 a ESPN devolve 0 em posse/passes/desarmes quando não tem o dado
    sem_dado = e.get("possessionPct", pd.Series(dtype=float)).fillna(0) == 0
    cols_zero = [c for c in ["possessionPct", "accuratePasses", "totalPasses", "passPct", "accurateCrosses",
                             "totalCrosses", "crossPct", "totalLongBalls", "accurateLongBalls", "longballPct",
                             "effectiveTackles", "totalTackles", "tacklePct", "interceptions",
                             "effectiveClearance", "totalClearance", "blockedShots"] if c in e]
    if cols_zero and len(e):  # há competições sem estatística de time nenhuma
        e.loc[sem_dado, cols_zero] = None
    # A ESPN às vezes publica o mesmo lance duas vezes (texto e minuto ±1 diferentes).
    v = pd.DataFrame(V)
    if len(v):
        v["placar_txt"] = v.texto.str.extract(r"((?:[^.!]+ \d+, ){1}[^.!]+ \d+)\.")[0].str.strip()
        gol = v.gol.fillna(False).astype(bool) & ~v.penalti_disputa.fillna(False).astype(bool)
        g = v[gol & v.placar_txt.notna()]
        dup_gol = pd.Series(False, index=v.index)
        dup_gol[g.index] = g.duplicated(["espn_id", "placar_txt"])
        # versão curta sem placar ("Rony (X) Goal at 76'") quando existe a versão completa do mesmo lance
        completos = g[["espn_id", "atleta1_espn_id", "minuto"]]
        curtos = v[gol & v.placar_txt.isna()]
        for i, (eid, atl, mi) in zip(curtos.index, curtos[["espn_id", "atleta1_espn_id", "minuto"]].values):
            c = completos[(completos.espn_id == eid) & (completos.atleta1_espn_id == atl)]
            if ((c.minuto - mi).abs() <= 1).any():
                dup_gol[i] = True
        v = v.sort_values(["espn_id", "tipo", "atleta1_espn_id", "atleta2_espn_id", "minuto"])
        perto = (v.groupby(["espn_id", "tipo", "atleta1_espn_id", "atleta2_espn_id"], dropna=False).minuto.diff().abs() <= 2)
        dup_outro = ~gol.reindex(v.index) & perto
        n0 = len(v)
        v = v[~(dup_gol.reindex(v.index) | dup_outro)].drop(columns="placar_txt").sort_index()
        print(f"  eventos duplicados removidos: {n0 - len(v)}")
    L = pd.DataFrame(L).drop_duplicates(["espn_id", "atleta_espn_id"])
    return p, e, L, v


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    p, e, L, V = processar(sorted((RAW / "summary").glob("*.json.gz")))
    A = [atleta(ler(x)) for x in sorted((RAW / "athletes").glob("*.json.gz"))]
    a = pd.DataFrame(A)
    a["altura_cm"] = (a.pop("altura_pol") * 2.54).round()
    a["peso_kg"] = (a.pop("peso_lb") * 0.4536).round()
    for nome, df in [("espn_partidas", p), ("espn_estat_clube", e), ("espn_escalacoes", L),
                     ("espn_eventos", V), ("espn_atletas", a)]:
        df.to_parquet(OUT / f"{nome}.parquet", index=False)
        print(f"{nome:18} {len(df):>7} linhas")

    # outras competições (scripts/coletar_outras.py): mesmas tabelas com a coluna `competicao`
    from coletar_outras import BASE, LIGAS
    partes = [[], [], [], []]
    for liga, nome in LIGAS.items():
        arqs = sorted((BASE / liga / "summary").glob("*.json.gz"))
        if not arqs:
            continue
        print(nome)
        for k, df in enumerate(processar(arqs)):
            partes[k].append(df.assign(competicao=nome))
    for nome, dfs in zip(["outras_partidas", "outras_estat_clube", "outras_escalacoes", "outras_eventos"], partes):
        if dfs:
            df = pd.concat(dfs, ignore_index=True)
            df.to_parquet(OUT / f"{nome}.parquet", index=False)
            print(f"{nome:18} {len(df):>7} linhas")


if __name__ == "__main__":
    main()
