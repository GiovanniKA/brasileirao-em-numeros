"""Baixa da ESPN as outras competições dos clubes da Série A e B: Série B, Copa do Brasil, Libertadores,
Sul-Americana, estaduais e Copa do Nordeste. Mesmo formato e cache de coletar_espn.py.

Filtro: Série B entra inteira; nas demais, só jogos com ao menos um clube que estava na Série A ou B
naquele ano (ou no anterior, porque temporadas como a de 2020 terminaram no ano seguinte).
Fichas de atleta vão para a mesma pasta da Série A (data/raw/espn/athletes), sem duplicar.

    .venv/bin/python scripts/coletar_outras.py                 # todas
    .venv/bin/python scripts/coletar_outras.py bra.2 2026      # uma liga / um ano
"""
import sys
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from coletar_espn import PARALELO, ler, get

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "data" / "raw" / "espn_outras"
ATLETAS = ROOT / "data" / "raw" / "espn" / "athletes"
API = "https://site.api.espn.com/apis/site/v2/sports/soccer"
CORE = "https://sports.core.api.espn.com/v2/sports/soccer/leagues"
LIGAS = {  # slug ESPN: nome
    "bra.2": "Série B", "bra.copa_do_brazil": "Copa do Brasil", "conmebol.libertadores": "Libertadores",
    "conmebol.sudamericana": "Sul-Americana", "bra.camp.paulista": "Paulista", "bra.camp.carioca": "Carioca",
    "bra.camp.gaucho": "Gaúcho", "bra.camp.mineiro": "Mineiro", "bra.copa_do_nordeste": "Copa do Nordeste",
}
ANOS = range(2008, 2027)


def times(liga_dir: Path, ano: int) -> set:
    p = liga_dir / "scoreboard" / f"{ano}.json.gz"
    if not p.exists():
        return set()
    return {c["team"]["id"] for e in ler(p).get("events", []) for c in e["competitions"][0]["competitors"]}


def main() -> None:
    args = sys.argv[1:]
    ligas = [a for a in args if a in LIGAS] or list(LIGAS)
    anos = [int(a) for a in args if a.isdigit()] or list(ANOS)
    serie_a = ROOT / "data" / "raw" / "espn"
    for liga in ligas:
        d = BASE / liga
        eventos = {}
        for ano in anos:
            sb = get(f"{API}/{liga}/scoreboard?dates={ano}&limit=1000", d / "scoreboard" / f"{ano}.json.gz") or {}
            ab = times(serie_a, ano) | times(serie_a, ano - 1) | times(BASE / "bra.2", ano) | times(BASE / "bra.2", ano - 1)
            for e in sb.get("events", []):
                ids = {c["team"]["id"] for c in e["competitions"][0]["competitors"]}
                if liga == "bra.2" or ids & ab:
                    eventos[e["id"]] = (e["status"]["type"]["completed"], e.get("date", ""))

        def jogo(item):
            eid, (fim, data) = item
            p = d / "summary" / f"{eid}.json.gz"
            # cópia salva antes do fim do jogo (início + 3 h) precisa ser baixada de novo
            if not (p.exists() and fim and data and p.stat().st_mtime > datetime.fromisoformat(data.replace("Z", "+00:00")).timestamp() + 3 * 3600):
                get(f"{API}/{liga}/summary?event={eid}", p)

        with ThreadPoolExecutor(PARALELO) as ex:
            list(ex.map(jogo, eventos.items()))
        print(f"{LIGAS[liga]}: {len(eventos)} jogos", flush=True)

    # fichas dos atletas novos (as da Série A já estão baixadas)
    atl = set()
    for p in BASE.glob("*/summary/*.json.gz"):
        for lado in ler(p).get("rosters", []):
            atl.update(x["athlete"]["id"] for x in lado.get("roster", []) if x.get("athlete", {}).get("id"))
    faltam = [a for a in atl if not (ATLETAS / f"{a}.json.gz").exists()]
    print(f"{len(atl)} atletas nas outras competições, {len(faltam)} novos a baixar", flush=True)
    with ThreadPoolExecutor(PARALELO) as ex:
        list(ex.map(lambda a: get(f"{CORE}/bra.1/athletes/{a}", ATLETAS / f"{a}.json.gz"), faltam))
    print("ok")


if __name__ == "__main__":
    main()
