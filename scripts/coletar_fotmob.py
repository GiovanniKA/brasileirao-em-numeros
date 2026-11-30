"""Estatística por jogador e por jogo do FotMob (Brasileirão Série A, liga 268), com autorização do FotMob (24/11/2026).

Condições (docs/autorizacoes): uso pessoal, volume baixo, sem contornar bloqueio, sem redistribuir, citar o FotMob.
Por isso: 1 consulta por jogo encerrado, pausa de 3 s, cache em disco (cada jogo baixado uma vez só) e parada
imediata em 403/429 ou qualquer erro de rede repetido.

    .venv/bin/python scripts/coletar_fotmob.py 2026 2025      # anos pedidos (padrão: 2026)
    .venv/bin/python scripts/coletar_fotmob.py 2024 --max 200 # no máximo 200 jogos novos nesta execução

O FotMob tem estatística de jogador desde 2020; mapa de chutes nos anos recentes.
Saídas: data/raw/fotmob/<ano>/liga.json e jogos/<id>.json.gz (só as partes úteis) ->
data/processed/fotmob_jogador_jogo.csv e fotmob_chutes.csv
"""
import argparse
import gzip
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "fotmob"
OUT = ROOT / "data" / "processed"
API = "https://www.fotmob.com/api/data"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"}
PAUSA = 3.0
VERSAO = 2  # 2: guarda também árbitro, público, estádio, estatística de time, eventos e momento do jogo
LIMITE_DIA = 400  # promessa do pedido: histórico baixado devagar, ao longo de vários dias
ANO_ATUAL = datetime.now().year


class Parar(Exception):
    pass


def get(url: str):
    time.sleep(PAUSA)
    for tentativa in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                raise Parar(f"FotMob respondeu {e.code}: paro aqui (a autorização pede para reduzir, não contornar)")
            if tentativa:
                raise Parar(f"erro {e.code} em {url}")
        except (urllib.error.URLError, TimeoutError) as e:
            if tentativa:
                raise Parar(f"sem rede: {e}")
        time.sleep(30)


def liga(ano: int) -> list:
    p = RAW / str(ano) / "liga.json"
    velho = not p.exists() or (ano >= ANO_ATUAL and time.time() - p.stat().st_mtime > 3600)
    if velho:
        d = get(f"{API}/leagues?id=268&season={ano}")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(d["fixtures"]["allMatches"]))
    return json.loads(p.read_text())


def baixados_hoje() -> int:
    hoje = datetime.now().date()
    return sum(datetime.fromtimestamp(f.stat().st_mtime).date() == hoje for f in RAW.glob("*/jogos/*.json.gz"))


def compactar(m: dict, d: dict) -> dict:
    """Só as partes úteis da resposta do FotMob (m: jogo da lista da liga; d: matchDetails)."""
    c = d.get("content") or {}
    mf = c.get("matchFacts") or {}
    est = (((c.get("stats") or {}).get("Periods") or {}).get("All") or {}).get("stats") or []
    return {"versao": VERSAO, "id": m["id"], "rodada": m.get("round"), "data": m["status"]["utcTime"], "casa": m["home"], "fora": m["away"],
               "placar": m["status"].get("scoreStr"), "playerStats": c.get("playerStats"), "shotmap": (c.get("shotmap") or {}).get("shots"),
               "lineup": c.get("lineup"), "infoBox": mf.get("infoBox"), "eventos": (mf.get("events") or {}).get("events"),
               "craque": (mf.get("playerOfTheMatch") or {}).get("id"),
               "estat_time": [{"grupo": g.get("title"), "chave": x.get("key"), "titulo": x.get("title"), "casa": (x.get("stats") or [None, None])[0],
                               "fora": (x.get("stats") or [None, None])[1]} for g in est for x in g.get("stats") or [] if x.get("type") != "title"],
               "momento": ((mf.get("momentum") or c.get("momentum") or {}).get("main") or {}).get("data")}


def coletar(anos, maximo: int) -> int:
    """Jogos novos do ano atual (a rodada) entram sempre, até `maximo`; histórico e complementos respeitam LIMITE_DIA."""
    novos = hist = 0
    teto_hist = min(maximo, max(0, LIMITE_DIA - baixados_hoje()))
    try:
        for ano in anos:
            jogos = [m for m in liga(ano) if m["status"].get("finished") and not m["status"].get("cancelled")]
            pasta = RAW / str(ano) / "jogos"
            pasta.mkdir(parents=True, exist_ok=True)
            novos_ano = [m for m in jogos if not (pasta / f"{m['id']}.json.gz").exists()]
            velhos = [m for m in jogos if (pasta / f"{m['id']}.json.gz").exists() and versao(pasta / f"{m['id']}.json.gz") < VERSAO]
            faltam = novos_ano + velhos  # jogos novos primeiro; depois completa os baixados na versão antiga
            print(f"{ano}: {len(jogos)} jogos encerrados, {len(novos_ano)} por baixar, {len(velhos)} por completar", flush=True)
            ids_rodada = {m["id"] for m in novos_ano} if ano >= ANO_ATUAL else set()
            for m in faltam:
                da_rodada = m["id"] in ids_rodada
                if novos >= maximo or (not da_rodada and hist >= teto_hist):
                    print(f"limite atingido (histórico: no máximo {LIMITE_DIA} por dia); o resto fica para a próxima")
                    break
                inicio = datetime.fromisoformat(m["status"]["utcTime"].replace("Z", "+00:00"))
                if datetime.now(timezone.utc) - inicio < timedelta(hours=3):  # estatística ainda pode mudar
                    continue
                d = get(f"{API}/matchDetails?matchId={m['id']}")
                guardar = compactar(m, d)
                with gzip.open(pasta / f"{m['id']}.json.gz", "wt") as f:
                    json.dump(guardar, f)
                novos += 1
                hist += not da_rodada
                if novos % 25 == 0:
                    print(f"  {novos} jogos baixados", flush=True)
    except Parar as e:
        print(e)
    return novos


def versao(arq: Path) -> int:
    with gzip.open(arq, "rt") as f:
        return json.load(f).get("versao", 1)


def nome_coluna(t: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in t.lower()).strip("_")


def processar():
    linhas, chutes, posicoes, jogos, eventos = [], [], [], [], []
    for arq in sorted(RAW.glob("*/jogos/*.json.gz")):
        ano = int(arq.parent.parent.name)
        with gzip.open(arq, "rt") as f:
            j = json.load(f)
        for pid, p in (j.get("playerStats") or {}).items():
            r = {"temporada": ano, "jogo_id": j["id"], "rodada": j["rodada"], "data": j["data"][:10], "jogador_fm": int(pid), "nome": p.get("name"),
                 "time": p.get("teamName"), "time_id": p.get("teamId"), "goleiro": p.get("isGoalkeeper")}
            for g in p.get("stats") or []:
                for k, v in (g.get("stats") or {}).items():
                    s = v.get("stat") or {}
                    r[nome_coluna(k)] = s.get("value")
                    if s.get("total") is not None and s.get("type") == "fractionWithPercentage":
                        r[nome_coluna(k) + "_tent"] = s.get("total")
            linhas.append(r)
        if j.get("versao", 1) >= 2:  # resumo do jogo e eventos
            ib = j.get("infoBox") or {}
            est, ref = ib.get("Stadium") or {}, ib.get("Referee") or {}
            lu = j.get("lineup") or {}
            r = {"temporada": ano, "jogo_id": j["id"], "rodada": j["rodada"], "data": j["data"][:10], "casa": j["casa"]["name"], "fora": j["fora"]["name"],
                 "placar": j["placar"], "arbitro": ref.get("text"), "estadio": est.get("name"), "cidade": est.get("city"), "capacidade": est.get("capacity"),
                 "gramado": est.get("surface"), "publico": ib.get("Attendance"),
                 "tecnico_casa": ((lu.get("homeTeam") or {}).get("coach") or {}).get("name"), "tecnico_fora": ((lu.get("awayTeam") or {}).get("coach") or {}).get("name"),
                 "formacao_casa": (lu.get("homeTeam") or {}).get("formation"), "formacao_fora": (lu.get("awayTeam") or {}).get("formation"), "craque_fm": j.get("craque")}
            for x in j.get("estat_time") or []:
                if x["chave"] and x["chave"] not in r:
                    r[x["chave"] + "_casa"], r[x["chave"] + "_fora"] = x["casa"], x["fora"]
            jogos.append(r)
            for e in j.get("eventos") or []:
                if e.get("type") not in ("Goal", "Card", "Substitution", "VAR"):
                    continue
                sw = e.get("swap") or [{}, {}]  # substituição: o primeiro entra, o segundo sai
                eventos.append({"temporada": ano, "jogo_id": j["id"], "minuto": e.get("time"), "acrescimo": e.get("overloadTime"), "tipo": e.get("type"),
                                "casa": e.get("isHome"), "jogador_fm": (e.get("player") or {}).get("id") or (sw[0].get("id") if e.get("type") == "Substitution" else None),
                                "nome": (e.get("player") or {}).get("name") or sw[0].get("name"), "saiu_fm": sw[1].get("id") if e.get("type") == "Substitution" else None,
                                "cartao": e.get("card"), "motivo": ((e.get("cardReason") or {}).get("defaultText")),
                                "var": ", ".join(((e.get("VAR") or {}).get("decision") or {}).get("value") or []), "contra": e.get("ownGoal"),
                                "lesao": e.get("injuredPlayerOut")})
        for lado in ("homeTeam", "awayTeam"):  # onde cada titular jogou: x = profundidade (0 gol próprio, 1 gol rival), y = largura
            t = (j.get("lineup") or {}).get(lado) or {}
            for p in t.get("starters") or []:
                h = p.get("horizontalLayout") or {}
                posicoes.append({"temporada": ano, "jogo_id": j["id"], "jogador_fm": p.get("id"), "nome": p.get("name"), "time": t.get("name"),
                                 "formacao": t.get("formation"), "posicao_id": p.get("positionId"), "x": h.get("x"), "y": h.get("y")})
        for s in j.get("shotmap") or []:
            chutes.append({"temporada": ano, "jogo_id": j["id"], "jogador_fm": s.get("playerId"), "nome": s.get("playerName"), "time_id": s.get("teamId"),
                           "minuto": s.get("min"), "x": s.get("x"), "y": s.get("y"), "xg": s.get("expectedGoals"), "xgot": s.get("expectedGoalsOnTarget"),
                           "tipo": s.get("eventType"), "situacao": s.get("situation"), "parte": s.get("shotType"), "gol": s.get("eventType") == "Goal",
                           "contra": bool(s.get("isOwnGoal")), "casa_id": j["casa"]["id"], "fora_id": j["fora"]["id"], "casa": j["casa"]["name"], "fora": j["fora"]["name"]})
    d = pd.DataFrame(linhas)
    d.to_csv(OUT / "fotmob_jogador_jogo.csv", index=False)
    pd.DataFrame(chutes).to_csv(OUT / "fotmob_chutes.csv", index=False)
    pd.DataFrame(posicoes).to_csv(OUT / "fotmob_posicoes.csv", index=False)
    pd.DataFrame(jogos).to_csv(OUT / "fotmob_jogos.csv", index=False)
    pd.DataFrame(eventos).to_csv(OUT / "fotmob_eventos.csv", index=False)
    if len(d):
        print(d.groupby("temporada").agg(jogos=("jogo_id", "nunique"), linhas=("nome", "size")).to_string())
        print(f"{len(chutes)} chutes; {d.shape[1]} colunas")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("anos", nargs="*", type=int, default=[ANO_ATUAL])
    a.add_argument("--max", type=int, default=400)
    a.add_argument("--so-processar", action="store_true")
    x = a.parse_args()
    if not x.so_processar:
        print(coletar(x.anos, x.max), "jogos novos")
    processar()
    sys.exit(0)
