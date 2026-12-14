# Estatística do Brasileirão

Projeto de dados sobre o Campeonato Brasileiro Série A: um banco SQLite com 24 temporadas (2003–2026), um modelo de
força próprio (Elo) validado fora da amostra, simulações de Monte Carlo para título, vagas e rebaixamento, um índice
de jogadores por função e um painel interativo. Um único comando atualiza tudo depois de cada rodada.

- **Relatório de fechamento:** [relatorios/temporada_2026.md](relatorios/temporada_2026.md)

## Destaques de 2026

- O Flamengo foi campeão com 82 pontos. O modelo tinha o Palmeiras como favorito da 8ª à 25ª rodada (pico de 80% de
  chance) e passou a apontar o Flamengo a partir da 26ª.
- Jogo a jogo, o modelo teve perda logarítmica de 1,00 em 341 partidas, contra 0,98 do mercado de apostas e 1,05 de um
  palpite fixo pelas médias históricas.
- Na véspera da última rodada, a combinação de resultados mais provável para o rebaixamento (13%) foi a que aconteceu.

## Como funciona

| Etapa | O que faz | Principais scripts |
|---|---|---|
| Coleta | Jogos, escalações, eventos e odds da ESPN; estatística por jogo do FotMob; scouts do Cartola; lesões e valores do Transfermarkt; bases abertas | `coletar_espn.py`, `coletar_outras.py`, `coletar_fotmob.py`, `coletar_cartola.py`, `coletar_transfermarkt.py` |
| Banco | Normaliza as fontes num SQLite com identificação própria de jogadores e correções manuais versionadas | `parse_espn.py`, `build_db.py`, `base_jogadores.py`, `manual/` |
| Modelo | Elo com todas as competições, mando, margem de gols e regressão à média; camada de placares por Poisson | `elo2.py`, `elo2_final.py`, `rebaixado.py` |
| Simulação | Monte Carlo do restante da temporada, com as regras de vaga da Libertadores e as finais das copas | `simular.py`, `ultima_rodada.py`, `por_rodada.py` |
| Avaliação | Validação temporal 2016–2025, incerteza dos parâmetros e comparação com o mercado | `experimentos*.py`, `incerteza.py`, `avaliacao_temporada.py` |
| Jogadores | Índice 0–100 por função, impacto, pontos gerados, estatística detalhada do FotMob | `jogadores.py`, `historias.py`, `externos.py` |
| Painel | Exporta os dados do painel interativo | `painel.py`, `painel_extra.py`, `painel_fotmob.py` |

## Como rodar

Requer Python 3.13 e [uv](https://github.com/astral-sh/uv).

```bash
uv venv .venv && VIRTUAL_ENV=.venv uv pip install -r requirements.txt
.venv/bin/python scripts/atualizar.py          # coleta, banco, modelo, simulações e painel, na ordem
.venv/bin/python -m unittest discover tests    # testes
```

Na primeira vez, `scripts/coletar_espn.py` baixa o histórico completo da ESPN (cerca de 2 horas; retoma de onde
parou). Os dados ficam em `data/`, fora do controle de versão, e são recriados pelos scripts.

## Modelo

- **Elo v2.** Um único rating por clube em todas as competições (Série A e B, Copa do Brasil, Libertadores,
  Sul-Americana, estaduais), com peso aprendido para cada uma. K ≈ 11 e 18,5% de regressão à média entre temporadas,
  escolhidos por ajuste bayesiano. Mando de campo medido nos dados (97 pontos), margem de gols com contexto e
  penalidade de 160 pontos para clubes já rebaixados. Detalhes em [relatorios/elo2.md](relatorios/elo2.md) e
  [relatorios/rebaixado.md](relatorios/rebaixado.md).
- **Do Elo ao placar.** A diferença de força vira a média de gols de cada lado; cada placar sai de uma distribuição de
  Poisson com um pequeno reforço nos empates.
- **Validação.** Cada temporada de 2016 a 2025 é prevista só com o que se sabia antes dela. O modelo vence as taxas
  históricas em todas e fica pouco atrás das odds de fechamento (perda logarítmica de 1,017 contra 0,998). Variações
  testadas e descartadas estão em [relatorios/experimentos_elo.md](relatorios/experimentos_elo.md) e
  [relatorios/modelo_complexo.md](relatorios/modelo_complexo.md).

## Relatórios

| Relatório | Conteúdo |
|---|---|
| [temporada_2026.md](relatorios/temporada_2026.md) | Fechamento de 2026: temporada rodada a rodada, calibração e desempenho jogo a jogo |
| [avaliacao_2026.md](relatorios/avaliacao_2026.md) | Modelo, mercado e palpite fixo em todos os jogos de 2026 |
| [ultima_rodada.md](relatorios/ultima_rodada.md) | Simulação da última rodada, com seis versões de sensibilidade |
| [elo2.md](relatorios/elo2.md) | Elo v2: etapas testadas e ajuste bayesiano |
| [rebaixado.md](relatorios/rebaixado.md) | Desempenho de clubes já rebaixados e a penalidade adotada |
| [incerteza.md](relatorios/incerteza.md) | Incerteza dos parâmetros e da tabela |
| [experimentos.md](relatorios/experimentos.md), [experimentos_elo.md](relatorios/experimentos_elo.md), [modelo_complexo.md](relatorios/modelo_complexo.md) | O que foi testado para melhorar o modelo |
| [virada_temporada.md](relatorios/virada_temporada.md) | Quanto do desempenho se repete de um ano para o outro |
| [dificuldade.md](relatorios/dificuldade.md) | Escalação provável e dificuldade 0–100 de cada jogo |
| [jogadores.md](relatorios/jogadores.md), [historias_jogadores.md](relatorios/historias_jogadores.md), [destaques.md](relatorios/destaques.md) | Índice de jogadores, pontos gerados, duplas e destaques |
| [fotmob_2026.md](relatorios/fotmob_2026.md) | Gols e xG em 2026 |
| [panorama.md](relatorios/panorama.md), [epocas.md](relatorios/epocas.md) | Tendências de 2003 a 2026 e as épocas do campeonato |

## Fontes e autorizações

| Fonte | O que entra | Período |
|---|---|---|
| API pública da ESPN | Jogos, escalações com minutos, eventos, estatísticas por clube e atleta, odds, outras competições | 2006–2026 |
| FotMob | Chutes com xG, passes, duelos e nota por jogo | 2024–2026 completos; 2020–2023 parciais |
| Cartola FC | Scouts por rodada e situação dos jogadores | 2014–2026 |
| Transfermarkt | Lesionados; fichas, transferências e valores (via [dcaribou/transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets)) | até 2026 |
| [leeofernandes1980/brasileirao-dataset](https://github.com/leeofernandes1980/brasileirao-dataset) | Base de partidas, gols e cartões | 2003–2026 |
| [adaoduque/Brasileirao_Dataset](https://github.com/adaoduque/Brasileirao_Dataset) | Arena, técnicos e formações | 2024–2025 |
| [football-data.co.uk](https://www.football-data.co.uk/brazil.php) | Odds de fechamento | 2012–2026 |
| caRtola (licença MIT) e repositórios públicos de Sofascore e FBref | Desarmes do Cartola e estatística detalhada complementar | variável |

FotMob, Cartola FC e Transfermarkt autorizaram por escrito a coleta para uso pessoal e não comercial, com volume
moderado e citação da fonte ([docs/autorizacoes](docs/autorizacoes/README.md)). Os dados brutos não são versionados
nem redistribuídos.

## Banco de dados

| Tabela | Grão | Observação |
|---|---|---|
| `partidas` | jogo | placar, rodada, público, árbitro, placar do 1º tempo, `espn_id` |
| `jogadores` | jogador | `jogador_id` próprio, ligado a ESPN e Transfermarkt; nascimento, posição, pé, valor de mercado |
| `escalacoes_espn` | jogador por jogo | titular, substituições, minutos, gols, assistências, chutes, cartões, defesas |
| `eventos` | lance | gols (com coordenadas), cartões, substituições, pênaltis |
| `estat_clube` | clube por jogo | posse, passes, cruzamentos, lançamentos, desarmes, chutes |
| `estat_ext`, `estat_jogador` | jogador por temporada | estatística detalhada de todas as fontes, com prioridade por fonte |
| `elo2` | jogo | Elo de cada lado antes da partida, em todas as competições |
| `classificacao` (view) | clube por temporada | sem punições do STJD |

## Qualidade e limites

- Gols por temporada batem com os placares; todos os gols e cartões têm `jogador_id`.
- Escalações da ESPN são parciais até cerca de 2012; posse, passes e desarmes por clube existem a partir de 2014.
- Estatística detalhada por jogador (passes, duelos, xG) só está completa de 2024 em diante.
- O modelo vê apenas placares; escalação, lesões e rodízio ficam de fora, e é onde o mercado leva vantagem.
- Correções manuais (mandos trocados, homônimos, gols sem jogo correspondente) estão em `manual/` e em
  `scripts/build_db.py`.

## Licença e uso

Projeto pessoal, sem fins comerciais. O código pode ser lido como portfólio; os dados seguem os termos de cada
fonte e não são redistribuídos. As skills de análise em `.claude/skills/` têm origem e licenças descritas em
`.claude/skills/ORIGEM.md`.
