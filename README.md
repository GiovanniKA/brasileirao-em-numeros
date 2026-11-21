# Estatística do Brasileirão

Banco SQLite da Série A de 2003 a 2026: partidas, gols, cartões, escalações com minutos jogados, estatísticas por clube (posse, passes certos, desarmes...), jogadores com ID próprio, movimentação entre clubes, transferências, valor de mercado e odds.

## Como usar

```bash
uv venv .venv && VIRTUAL_ENV=.venv uv pip install -r requirements.txt
.venv/bin/python scripts/coletar_espn.py      # bruto da ESPN (retoma de onde parou; ~2h na 1ª vez)
.venv/bin/python scripts/parse_espn.py        # bruto -> data/processed/*.parquet
.venv/bin/python scripts/build_db.py --atualizar   # baixa as outras fontes e monta data/brasileirao.db
.venv/bin/python scripts/panorama.py          # relatorios/panorama.md
.venv/bin/python scripts/elo.py               # Elo + validação -> relatorios/elo.md, tabela elo
.venv/bin/python scripts/simular.py 2026      # Monte Carlo do resto da temporada -> relatorios/simulacao_2026.md
```

Para rodadas novas, um comando faz tudo na ordem (~3 min):

```bash
.venv/bin/python scripts/atualizar.py
```

Ele roda coleta da ESPN, calendário das outras competições, banco, Elo, simulação, jogadores, previsões e os CSVs do painel.

## Relatórios e painel

| Arquivo | O quê |
|---|---|
| [relatorios/panorama.md](relatorios/panorama.md) | Tendências do campeonato 2003–2026 |
| [relatorios/elo.md](relatorios/elo.md) | Modelo Elo e validação |
| [relatorios/simulacao_2026.md](relatorios/simulacao_2026.md) | Probabilidades de título, G4, G6 e rebaixamento |
| [relatorios/previsoes_2026.md](relatorios/previsoes_2026.md) | Próximos jogos, modelo x mercado, e conferência dos já jogados |
| [relatorios/jogadores.md](relatorios/jogadores.md) | Jogadores 2016–2026, foco em Palmeiras, Flamengo e Corinthians |
| [relatorios/experimentos.md](relatorios/experimentos.md) | Tentativas de melhorar o modelo e a literatura |
| [relatorios/experimentos_elo.md](relatorios/experimentos_elo.md) | Variações do Elo: K inicial, mando variável, odds na atualização (nenhuma melhora relevante) |
| [relatorios/resumo_2026-11-20.md](relatorios/resumo_2026-11-20.md) | Resumo do trabalho da noite de 19 para 20/11 |
| [docs/decisoes-do-modelo.md](docs/decisoes-do-modelo.md) | Como o modelo e as análises devem ser feitos (questionário) |
| [relatorios/virada_temporada.md](relatorios/virada_temporada.md) | Quanto do desempenho se repete de um ano para o outro, e por quê |
| [relatorios/elo2.md](relatorios/elo2.md) | Elo v2: todas as competições, etapas testadas e ajuste bayesiano |
| [relatorios/modelo_complexo.md](relatorios/modelo_complexo.md) | Modelo simples x gradient boosting |
| [relatorios/jogadores_todas.md](relatorios/jogadores_todas.md) | Jogadores em todas as competições, dificuldade de cada competição |
| [relatorios/dificuldade.md](relatorios/dificuldade.md) | Escalação provável e fator de dificuldade 0–100 de cada jogo |
| [relatorios/historias_jogadores.md](relatorios/historias_jogadores.md) | Índice por posição, pontos gerados, duplas, mapa de gols, decisivos, custo-benefício |
| [relatorios/incerteza.md](relatorios/incerteza.md) | Faixa do Elo e da simulação; posição compatível com a campanha |
| [relatorios/epocas.md](relatorios/epocas.md) | Épocas do campeonato: corte escolhido pelos dados (2010) |
| [relatorios/destaques.md](relatorios/destaques.md) | Melhores por função (geral, por temporada e seleções de PAL/FLA/COR), fora da curva e "habilidade ou sorte" |

`scripts/prever.py` guarda cada previsão em `data/processed/previsoes_historico.csv`; a última feita antes do apito é a que vale na conferência.

## Modelo (Elo + simulação)

- Elo com margem de gols, mando medido nos dados (97 pontos), regressão à média entre temporadas; probabilidades de casa/empate/fora por um modelo de Poisson em cima da diferença de Elo.
- Parâmetros escolhidos só com 2006–2015; validação walk-forward 2016–2025: o Elo vence as taxas históricas em todas as 10 temporadas e fica atrás das odds de fechamento (log loss 1,021 contra 0,998). Detalhes em [relatorios/elo.md](relatorios/elo.md).
- A simulação atualiza o Elo dentro de cada simulação e desempata por pontos, vitórias, saldo e gols pró.
- `scripts/experimentos.py` testa melhorias na mesma régua (ataque/defesa, chutes, escalação, distância, região, calendário com outras competições via `scripts/coletar_calendario.py`, "nada em jogo") e compara com a literatura: [relatorios/experimentos.md](relatorios/experimentos.md). Só a força da escalação ajudou, e ela só vale para previsão pré-jogo.

## Fontes

| Fonte | O que entra | Período |
|---|---|---|
| [leeofernandes1980/brasileirao-dataset](https://github.com/leeofernandes1980/brasileirao-dataset) | Base de partidas, gols e cartões (nomes) | 2003–2026 |
| [adaoduque/Brasileirao_Dataset](https://github.com/adaoduque/Brasileirao_Dataset) | Arena, técnicos e formações | 2024–2025 |
| ESPN, outras competições (`scripts/coletar_outras.py`) | Série B, Copa do Brasil, Libertadores, Sul-Americana, Paulista, Carioca, Gaúcho, Mineiro e Copa do Nordeste, só jogos de clubes da A/B no ano | 2008–2026 |
| API pública da ESPN (`site.api.espn.com`) | Escalações com ID de atleta, substituições, eventos com minuto (e coordenadas dos gols), estatísticas por clube e por atleta, estádio, público, árbitro, ficha do atleta | 2006–2026 |
| [Transfermarkt via dcaribou/transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets) | Ficha do jogador (pé, posição detalhada), transferências com valor, histórico de valor de mercado | dump até 6/7/2026 |
| [football-data.co.uk](https://www.football-data.co.uk/brazil.php) | Odds de fechamento (Pinnacle, Bet365, média, máxima) | 2012–2026 |

O Sofascore foi descartado: a API pública bloqueia clientes que não são navegador.

## Tabelas principais

| Nome | Grão | Observação |
|---|---|---|
| `partidas` | jogo | + `espn_id`, público, árbitro, placar do 1º tempo |
| `jogadores` | jogador | `jogador_id` próprio; `fonte` = `espn`, `espn_dividido` (homônimos separados) ou `nome` (sem ID externo); `espn_id`, `tm_id`, nascimento, nacionalidade, posição, altura, pé, valor de mercado |
| `escalacoes_espn` | jogador por jogo | titular, entrou/saiu, **minutos**, gols, assistências, chutes, faltas, cartões, defesas |
| `eventos` | lance | gols (tipo, assistência, coordenadas), cartões, substituições, pênaltis perdidos/defendidos |
| `estat_clube` | clube por jogo | posse, passes e passes certos, cruzamentos, lançamentos, desarmes, interceptações, cortes, chutes, defesas |
| `gols_unificados` (view) | gol | 2003–2026 com `jogador_id`; ESPN quando bate com o placar, senão a fonte antiga |
| `gols`, `cartoes` | evento | fonte antiga, agora com `jogador_id` |
| `jogador_temporada` (view) | jogador × clube × temporada | jogos, minutos, gols, assistências, cartões |
| `movimentacoes` | troca de clube | vista nas escalações, com `confirmada_tm` e valor da transferência |
| `transferencias`, `valor_mercado` | evento | Transfermarkt, só jogadores ligados |
| `odds` | jogo | 2012+ |
| `clubes` | clube | IDs na ESPN e no Transfermarkt |
| `classificacao` (view) | clube × temporada | sem punições do STJD |
| `cobertura` (view) | temporada | o que cada fonte cobre |

## Qualidade e limites

- **Gols:** o total por temporada em `gols_unificados` bate com os placares; 100% dos gols e cartões têm `jogador_id`.
- **Escalações ESPN:** parciais até ~2012 (17 atletas por jogo em 2006, ~45 a partir de 2014).
- **Posse, passes, desarmes:** só a partir de 2014.
- **Ligação com o Transfermarkt:** 77% dos jogadores que estrearam a partir de 2025, 60% em 2020–24 e só 8% em 2006–09. O dump só tem quem passou por ligas cobertas a partir de ~2012.
- **Movimentações:** 99% confirmadas pelo Transfermarkt em 2015–2024; em 2025+ o dump parou em julho de 2026.
- **IDs só por nome (2.083):** jogadores de 2003–2005 ou fora da ESPN; o mesmo atleta em clubes diferentes vira IDs diferentes.
- **Correções aplicadas:** mando de Flamengo × Botafogo (2009, R12); gols e cartões de 2003–2013 religados aos jogos (vinham com ID do Sofascore); lances duplicados da ESPN removidos; 26 IDs da ESPN que juntavam homônimos separados.
- **Sem jogo:** 6 gols do Santos em 2003 (rodadas 14–15 sem partida correspondente).

## Skills do projeto

`.claude/skills/` tem skills de análise esportiva (Elo, simulação, validação temporal, leakage) instaladas após varredura com SkillSpector. Origem e licenças em `.claude/skills/ORIGEM.md`.
