"""Traz as versões novas das fontes externas (rodada a rodada). Rápido: só baixa o que mudou.

- caRtola (MIT): git pull da pasta de dados (o autor publica as rodadas do Cartola FC de 2026).
- wiUl (Sofascore 2026): baixa o CSV de novo só se o repositório tiver commit novo.
Se a rede falhar, segue com o que já está no disco.
"""
import json
import subprocess
import urllib.request
from pathlib import Path

EXT = Path(__file__).resolve().parent.parent / "data" / "raw" / "externos"
WIUL = "wiUl/scrapping-brasileirao-sofascore"


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "estatistica-brasileirao"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def cartola():
    pasta = EXT / "cartola"
    if not (pasta / ".git").exists():
        print("caRtola: pasta ausente, pulei")
        return
    antes = subprocess.run(["git", "-C", pasta, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    r = subprocess.run(["git", "-C", pasta, "pull", "--ff-only", "-q"], capture_output=True, text=True)
    depois = subprocess.run(["git", "-C", pasta, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    print("caRtola:", "sem rede ou erro, mantive a cópia" if r.returncode else ("atualizado" if antes != depois else "sem novidade"))


def wiul():
    marca = EXT / "sofascore26" / ".commit"
    try:
        sha = json.loads(get(f"https://api.github.com/repos/{WIUL}/commits?per_page=1"))[0]["sha"]
        if marca.exists() and marca.read_text() == sha:
            print("Sofascore (wiUl): sem novidade")
            return
        dado = get(f"https://raw.githubusercontent.com/{WIUL}/{sha}/data/brasileirao_2026_player_stats.csv")
    except OSError as e:
        print("Sofascore (wiUl): sem rede ou erro, mantive a cópia:", e)
        return
    (EXT / "sofascore26" / "brasileirao_2026_player_stats.csv").write_bytes(dado)
    marca.write_text(sha)
    print("Sofascore (wiUl): atualizado para", sha[:7])


if __name__ == "__main__":
    cartola()
    wiul()
