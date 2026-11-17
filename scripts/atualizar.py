"""Atualiza tudo depois de uma rodada (ou antes de um jogo, para pegar escalações e odds).

    .venv/bin/python scripts/atualizar.py           # ~3 min
"""
import subprocess
import sys
from pathlib import Path

PY = sys.executable
S = Path(__file__).resolve().parent
PASSOS = [
    ["coletar_espn.py", "2026"],      # jogos novos, escalações e odds da ESPN
    ["coletar_calendario.py"],        # Copa do Brasil, Libertadores, Sul-Americana
    ["parse_espn.py"],
    ["build_db.py", "--atualizar"],   # recria o banco (apaga elo/simulacao/previsoes)
    ["elo.py"],
    ["simular.py", "2026"],
    ["jogadores.py"],
    ["destaques.py"],
    ["prever.py"],
    ["panorama.py"],
    ["painel.py"],
]

for passo in PASSOS:
    print(f"\n== {' '.join(passo)}", flush=True)
    subprocess.run([PY, str(S / passo[0]), *passo[1:]], check=True)
print("\nTudo atualizado.")
