"""Calendário das outras competições dos clubes da Série A (ESPN): Copa do Brasil, Libertadores, Sul-Americana.

Guarda só o necessário para descanso/calendário: data, competição e IDs ESPN dos dois times.
Saída: data/processed/calendario_outras.csv

    .venv/bin/python scripts/coletar_calendario.py
"""
import csv
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAIDA = ROOT / "data" / "processed" / "calendario_outras.csv"
LIGAS = {"bra.copa_do_brazil": "Copa do Brasil", "conmebol.libertadores": "Libertadores",
         "conmebol.sudamericana": "Sul-Americana"}


def main() -> None:
    linhas = []
    for liga, nome in LIGAS.items():
        for ano in range(2012, 2027):
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/scoreboard?dates={ano}&limit=1000"
            req = urllib.request.Request(url, headers={"User-Agent": "brasileirao-estatistica/0.1"})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)
            for e in d.get("events", []):
                c = e["competitions"][0]["competitors"]
                linhas.append([e["id"], nome, e["date"], c[0]["team"]["id"], c[1]["team"]["id"]])
            time.sleep(0.3)
        print(nome, sum(1 for x in linhas if x[1] == nome), "jogos")
    with SAIDA.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["espn_id", "competicao", "data_hora_utc", "time1_espn_id", "time2_espn_id"])
        w.writerows({tuple(x) for x in linhas})


if __name__ == "__main__":
    main()
