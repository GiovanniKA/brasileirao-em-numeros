# Estatística do Brasileirão

Banco SQLite com a Série A de 2003 a 2026 (partidas, gols, cartões, estatísticas por clube e escalações) e análises em cima dele.

## Como usar

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/build_db.py --atualizar   # baixa as fontes e monta data/brasileirao.db
.venv/bin/python scripts/panorama.py               # gera relatorios/panorama.md
sqlite3 data/brasileirao.db                         # consultas livres
```

## Fontes

| Fonte | O que entra |
|---|---|
| [leeofernandes1980/brasileirao-dataset](https://github.com/leeofernandes1980/brasileirao-dataset) (camada silver) | Base de 2003–2026; 2024+ vem da API do Sofascore e é atualizada a cada rodada |
| [adaoduque/Brasileirao_Dataset](https://github.com/adaoduque/Brasileirao_Dataset) | Arena, técnicos e formações de 2024 e 2025 |

Validação: 2003–2023 bate 100% com o dataset original (mesmos IDs) e os placares de 2024 batem 380/380. Os campeões calculados conferem com os reais.

## Tabelas e views

| Nome | Grão | Cobertura |
|---|---|---|
| `partidas` | 1 linha por jogo | 2003–2026 (`status = 'notstarted'` para jogos futuros de 2026) |
| `gols` | 1 por gol | 2003–2026 (2026 incompleto: cerca de 56% dos gols com autor) |
| `cartoes` | 1 por cartão | 2003–2026 (`minuto` nulo quando desconhecido) |
| `estatisticas` | 1 por clube por jogo | chutes, posse, passes, faltas, escanteios |
| `escalacoes` | 1 por atleta por jogo | só 2024+ |
| `jogos_clube` (view) | 1 por clube por jogo encerrado | base para análises de time |
| `classificacao` (view) | 1 por clube por temporada | não aplica punições do STJD |

## Limites conhecidos

- Atletas sem ID: apelidos curtos ("Souza", "Alex", "Pedro") podem juntar jogadores diferentes.
- 2026 sem arena, técnico e formação; estatísticas de 2026 com cerca de 55% de cobertura.
- Se faltar algo, o próximo passo é scraping do Sofascore (a mesma fonte que o leeofernandes usa).

## Skills do projeto

`.claude/skills/` tem skills de análise esportiva (Elo, simulação, validação temporal, leakage) instaladas após varredura com SkillSpector. Origem e licenças em `.claude/skills/ORIGEM.md`.
