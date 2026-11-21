"""Baixa o bruto da API pública da ESPN (Série A, 2006 em diante) para data/raw/espn/.

Só baixa o que falta: rodar de novo retoma de onde parou. Jogos ainda não encerrados
são baixados de novo a cada execução.

    .venv/bin/python scripts/coletar_espn.py            # tudo
    .venv/bin/python scripts/coletar_espn.py 2026       # só uma temporada (calendário)
"""
import gzip
import os
import json
import sys
import time
import urllib.request
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "espn"
SITE = "https://site.api.espn.com/apis/site/v2/sports/soccer/bra.1"
CORE = "https://sports.core.api.espn.com/v2/sports/soccer/leagues/bra.1"
ANOS = range(2006, 2027)
PARALELO = int(os.environ.get("COLETA_PARALELO", 3))  # pedidos simultâneos (ritmo moderado)
PAUSA = 0.3
DESCARTAR = {"standings", "news", "lastFiveGames", "leaders", "seasonseries", "videos", "broadcasts", "meta"}
SEM_IMAGEM = {"links", "headshot", "jerseyImages", "flag", "logo", "logos", "images"}


def podar(x):
    """Tira imagens/links e blocos que recalculamos do banco (tabela, notícias...)."""
    if isinstance(x, dict):
        return {k: podar(v) for k, v in x.items() if k not in SEM_IMAGEM}
    if isinstance(x, list):
        return [podar(v) for v in x]
    return x


def get(url: str, destino: Path, tentativas: int = 4) -> dict | None:
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "brasileirao-estatistica/0.1"})
            with urllib.request.urlopen(req, timeout=30) as r:
                dados = json.load(r)
            if "summary" in destino.parts:
                dados = podar({k: v for k, v in dados.items() if k not in DESCARTAR})
            destino.parent.mkdir(parents=True, exist_ok=True)
            tmp = destino.with_name(destino.name + ".tmp")  # grava inteiro e só então aparece com o nome final
            with gzip.open(tmp, "wt", encoding="utf-8") as f:
                json.dump(dados, f, ensure_ascii=False)
            tmp.replace(destino)
            time.sleep(PAUSA)
            return dados
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 ** (i + 1))
        except Exception:
            time.sleep(2 ** (i + 1))
    print("falhou:", url, file=sys.stderr)
    return None


def ler(p: Path) -> dict:
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return json.load(f)


def main() -> None:
    anos = [int(a) for a in sys.argv[1:]] or list(ANOS)

    # 1. calendário: lista de jogos por ano civil (sempre atualiza)
    eventos = {}
    for ano in anos:
        d = get(f"{SITE}/scoreboard?dates={ano}&limit=1000", RAW / "scoreboard" / f"{ano}.json.gz")
        for e in (d or {}).get("events", []):
            eventos[e["id"]] = (e["status"]["type"]["completed"], e.get("date", ""))
    print(f"{len(eventos)} jogos no calendário")

    # 2. detalhe de cada jogo (estatísticas, escalações, eventos)
    def jogo(item):
        eid, (encerrado, data) = item
        p = RAW / "summary" / f"{eid}.json.gz"
        # cópia salva antes do fim do jogo (início + 3 h) precisa ser baixada de novo
        if p.exists() and encerrado and data and p.stat().st_mtime > datetime.fromisoformat(data.replace("Z", "+00:00")).timestamp() + 3 * 3600:
            return
        get(f"{SITE}/summary?event={eid}", p)

    with ThreadPoolExecutor(PARALELO) as ex:
        for i, _ in enumerate(ex.map(jogo, eventos.items()), 1):
            if i % 500 == 0:
                print(f"  jogos {i}/{len(eventos)}", flush=True)

    # 3. ficha de cada atleta que aparece nas escalações
    atletas = set()
    for p in (RAW / "summary").glob("*.json.gz"):
        for lado in ler(p).get("rosters", []):
            atletas.update(x["athlete"]["id"] for x in lado.get("roster", []))
    faltam = [a for a in atletas if not (RAW / "athletes" / f"{a}.json.gz").exists()]
    print(f"{len(atletas)} atletas, {len(faltam)} a baixar")
    with ThreadPoolExecutor(PARALELO) as ex:
        for i, _ in enumerate(ex.map(lambda a: get(f"{CORE}/athletes/{a}", RAW / "athletes" / f"{a}.json.gz"), faltam), 1):
            if i % 1000 == 0:
                print(f"  atletas {i}/{len(faltam)}", flush=True)
    print("ok")


if __name__ == "__main__":
    main()
