# Estatística do Brasileirão

Banco SQLite com 24 temporadas da Série A (2003–2026), modelo de força próprio (Elo) validado fora da amostra, simulações de Monte Carlo para título, vagas e rebaixamento, índice de jogadores por função e painel interativo. Um comando atualiza tudo depois de cada rodada.

Abra o [painel interativo](docs/painel.html) (arquivo único, funciona offline depois de baixado; só dados do modelo, sem estatística por jogador) e veja o recap de 2026 em probabilidades ([página HTML](docs/recap/index.html), que abre offline no navegador depois de baixada, ou [PDF](docs/recap.pdf)) e o [relatório de fechamento](relatorios/temporada_2026.md).

## Destaques de 2026

- O Flamengo foi campeão com 82 pontos. O modelo tinha o Palmeiras como favorito da 8ª à 25ª rodada (pico de 80% de chance) e passou a apontar o Flamengo a partir da 26ª.
- Jogo a jogo, o modelo teve perda logarítmica de 1,00 em 341 partidas, contra 0,98 do mercado de apostas e 1,05 de um palpite fixo pelas médias históricas.
- Na véspera da última rodada, a combinação de resultados mais provável para o rebaixamento (13%) foi a que aconteceu.

## Como funciona

| Etapa | O que faz |
|---|---|
| Coleta | Jogos, escalações, eventos e odds da ESPN; estatística por jogo do FotMob; scouts do Cartola; lesões e valores do Transfermarkt; bases abertas |
| Banco | Normaliza as fontes num SQLite, com identificação própria de jogadores e correções manuais versionadas (`manual/`) |
| Modelo | Elo com todas as competições, mando, margem de gols e regressão à média; placares por Poisson |
| Simulação | Monte Carlo do restante da temporada, com as regras de vaga da Libertadores e as finais das copas |
| Avaliação | Validação temporal 2016–2025, incerteza dos parâmetros e comparação com o mercado |
| Jogadores | Índice 0–100 por função, impacto e pontos gerados |
| Painel | Exporta os dados do painel interativo (`painel/`) |

Os scripts estão em `scripts/`, um por etapa, e os resultados de cada análise em `relatorios/`.

Para refazer o painel depois de atualizar os dados: `python3 scripts/montar_painel_html.py caminho/do/d3.min.js --derivados` (d3 v7, do npm) gera `dist/painel-derivados.html`.

## Rodar

Python 3.13 e [uv](https://github.com/astral-sh/uv).

```bash
uv venv .venv && VIRTUAL_ENV=.venv uv pip install -r requirements.txt
.venv/bin/python scripts/atualizar.py          # coleta, banco, modelo, simulações e painel, na ordem
.venv/bin/python -m unittest discover tests    # testes
```

Na primeira vez, `scripts/coletar_espn.py` baixa o histórico completo da ESPN (cerca de 2 horas; retoma de onde parou). Os dados ficam em `data/`, fora do Git, e são recriados pelos scripts.

## Modelo

- **Elo v2.** Um rating por clube em todas as competições, com peso aprendido para cada uma. K ≈ 11 e 18,5% de regressão à média entre temporadas, por ajuste bayesiano. Mando de 97 pontos medido nos dados, margem de gols com contexto e penalidade de 160 pontos para clubes já rebaixados ([elo2](relatorios/elo2.md), [rebaixado](relatorios/rebaixado.md)).
- **Do Elo ao placar.** A diferença de força vira a média de gols de cada lado; cada placar sai de uma distribuição de Poisson com um reforço nos empates.
- **Validação.** Cada temporada de 2016 a 2025 é prevista só com o que se sabia antes dela. O modelo vence as taxas históricas em todas e fica pouco atrás das odds de fechamento (perda logarítmica de 1,017 contra 0,998). O que foi testado e descartado está em [experimentos_elo](relatorios/experimentos_elo.md) e [modelo_complexo](relatorios/modelo_complexo.md).

## Dados e limites

Fontes: ESPN, FotMob, Cartola FC, Transfermarkt, football-data.co.uk (odds de fechamento) e alguns conjuntos abertos. FotMob, Cartola FC e Transfermarkt autorizaram por escrito a coleta para uso pessoal e não comercial, com volume moderado e citação da fonte. Os dados brutos não são versionados nem redistribuídos.

- Tabelas principais: `partidas`, `jogadores`, `escalacoes_espn`, `eventos`, `estat_clube`, `estat_ext`, `estat_jogador`, `elo2` e a view `classificacao`.
- Escalações da ESPN são parciais até cerca de 2012; estatística por clube existe desde 2014 e a detalhada por jogador só está completa de 2024 em diante.
- O modelo vê apenas placares; escalação, lesões e rodízio ficam de fora, e é onde o mercado leva vantagem.

## Licença

MIT, veja [LICENSE](LICENSE). Os dados seguem os termos de cada fonte.

Feito em conjunto com o [Claude Code](https://claude.com/claude-code), usado como ferramenta de desenvolvimento.
