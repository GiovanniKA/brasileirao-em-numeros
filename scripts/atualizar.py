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
    ["coletar_calendario.py"],
    ["coletar_outras.py"],            # Série B, copas (Copa do Brasil, Libertadores, Sul-Americana) e estaduais
    ["parse_espn.py"],
    ["build_db.py", "--atualizar"],   # recria o banco (apaga elo/simulacao/previsoes)
    ["elo.py"],
    ["elo2.py"],                      # Elo v2: etapas com todas as competições
    ["elo2_final.py"],                # ajuste bayesiano e modelo usado na simulação (~5 min)
    ["simular.py", "2026"],
    ["ultima_rodada.py"],             # só faz algo quando falta uma rodada (jogos simultâneos)
    ["jogadores.py"],
    ["destaques.py"],
    ["dificuldade.py"],               # escalação provável e dificuldade 0-100
    ["atualizar_fontes.py"],          # rodadas novas do caRtola e do Sofascore (wiUl), só se mudaram
    ["coletar_cartola.py"],           # scouts da API do Cartola (autorizado), só rodadas novas
    ["coletar_fotmob.py", "2026", "--max", "60"],  # estatística por jogo do FotMob (autorizado), só jogos novos
    ["coletar_transfermarkt.py"],     # lesionados da liga no Transfermarkt (autorizado), 1 página
    ["cartola.py"],                   # desarmes e passes errados do Cartola (repositório caRtola, MIT)
    ["historias.py"],                 # índice por posição e histórias de jogadores
    ["incerteza.py"],
    ["epocas.py"],
    ["prever.py"],
    ["panorama.py"],
    ["painel.py"],
    ["painel_extra.py"],
    ["externos.py"],                  # estatística detalhada de repositórios públicos (2024 e 2026)
    ["base_jogadores.py"],            # base própria: todas as fontes + correções de manual/
    ["painel_fotmob.py"],             # xG dos times, chutes de cada jogador e lesionados para o painel
    ["por_rodada.py"],                # a temporada rodada a rodada (tabela e chances de cada momento)
    ["avaliacao_temporada.py"],       # modelo x mercado jogo a jogo na temporada
]

for passo in PASSOS:
    print(f"\n== {' '.join(passo)}", flush=True)
    subprocess.run([PY, str(S / passo[0]), *passo[1:]], check=True)
print("\nTudo atualizado.")
