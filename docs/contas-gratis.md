# Contas grátis: o que criar e onde pôr a chave

Você cria as contas e copia a chave para o arquivo `.env`, na raiz do projeto. Esse arquivo não vai para o GitHub
(está no `.gitignore`). Eu nunca digito senha nem chave: só leio o `.env` quando um script roda.

Modelo do arquivo: `.env.example`. Copie para `.env` e preencha só o que tiver.

| Ordem | Site | O que libera | Plano grátis | Onde pegar a chave | Linha no `.env` |
|---|---|---|---|---|---|
| 1 | API-Football (api-football.com) | estatística por jogador e por jogo: passes, desarmes, duelos, dribles, nota | 100 consultas por dia; confirmar no painel quais temporadas o plano grátis libera | dashboard.api-football.com, menu "Account" | `API_FOOTBALL_KEY=` |
| 2 | Kaggle (kaggle.com) | download de bases públicas (ex.: Cartola 2014–2017 de outro autor, para conferir) | grátis | Settings > API > "Create New Token" (baixa um kaggle.json; copie os dois valores) | `KAGGLE_USERNAME=` e `KAGGLE_KEY=` |
| 3 | FootyStats (footystats.org) | estatística de jogador por temporada | plano grátis limitado; o CSV de jogadores pode ser pago | área "API" depois do login | `FOOTYSTATS_KEY=` |

## Como a coleta vai funcionar (depois das chaves)

- **API-Football** primeiro, porque tem o que mais falta (passes, duelos e dribles de 2025). Com 100 consultas por dia,
  cada consulta traz um jogo inteiro. A temporada tem 380 jogos, então um ano leva cerca de 4 dias. O script guarda o
  que já baixou e continua do ponto onde parou no dia seguinte. Depois disso, entram só os cerca de 10 jogos de cada rodada.
- **Kaggle:** baixo uma vez só o que for útil e não estiver no caRtola, e confiro contra o que já temos.
- **FootyStats:** primeiro vejo o que o plano grátis entrega de fato. Se for pouco, deixo de lado.

Tudo que chegar entra na base própria (`scripts/base_jogadores.py`) como mais uma fonte, ligado aos nossos jogadores.
