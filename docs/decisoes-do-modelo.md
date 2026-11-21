# Decisões do modelo (questionário de 19/11/2026)

Guia para o Elo, as previsões e as análises daqui em diante. Cada decisão tem o que você respondeu, como vou implementar e o que ainda precisa ser testado.

## 1. Objetivo e régua

| Tema | Decisão | Como implementar |
|---|---|---|
| Objetivo | Explicar e entender, com previsão como consequência, sempre com lógica | Cada peça do modelo precisa de um porquê que dê para contar |
| Régua | Erro de probabilidade (log loss/RPS fora da amostra) + bom senso quando o número deixa de fazer sentido ou a análise fica dúbia | Toda mudança mostra a métrica e um exemplo concreto (ranking, jogo, temporada) para checagem de bom senso |
| Odds | Só como régua, nunca como entrada | O mercado mede o quão perto chegamos e onde discordamos |
| Complexidade | Dois modelos lado a lado | Um simples e explicável (Elo + Poisson) e um mais complexo (ex.: gradient boosting), sempre comparados |

## 2. Elo

| Tema | Decisão | Como implementar |
|---|---|---|
| Dois Elos | Um **geral** (comparação de força, K escolhido pelos dados) e um **de momento** (com multiplicador de fase), usado para simular partidas | Mesmo motor, K e regressão diferentes; o de momento é testado em previsão de jogos |
| K | Os dados decidem | Literatura como ponto de partida, teste fora da amostra, ajuste fino bayesiano |
| Virada de temporada | Os dados decidem, mas investigando o porquê | Estudo histórico: quanto da pontuação de um ano se repete no seguinte, por clube e por época, e o que explica (troca de elenco, dinheiro, técnico) |
| Margem de gols | Ajustar pelo contexto | Gol que muda o resultado pesa mais; gol em jogo já decidido ou com superioridade numérica (expulsão) pesa menos, usando os eventos minuto a minuto |
| Competições | Peso aprendido nos dados | Cada competição (A, B, Copa do Brasil, Libertadores, Sul-Americana, estaduais) ganha um peso escolhido pelo teste |
| Estaduais | Todos os jogos, com o peso da competição | Clubes pequenos ganham rating próprio, começando abaixo da média |
| Mando | Valor geral que se atualiza todo ano, adaptado a cada clube e a cada estádio | Mando da liga por ano + desvio de cada clube puxado para a média + efeito do estádio (casa de verdade, estádio emprestado, campo neutro) |

## 3. Abordagem estatística

| Tema | Decisão | Como implementar |
|---|---|---|
| Parâmetros | Literatura para começar, testes para adaptar, bayesiano no ajuste fino | Ponto de partida: World Football Elo e FiveThirtyEight; grade com teste fora da amostra; por fim, faixa de valores prováveis de cada parâmetro |
| Incerteza | Estudar e decidir mais à frente | Por enquanto, margem onde muda a conclusão (como no impacto em campo) |
| Épocas | Duas visões, mesma régua: histórico completo e recorte por época | O ano de corte (ex.: pré e pós-2010) é escolhido pelos dados, onde o comportamento do campeonato muda |

## 4. Jogadores

| Tema | Decisão | Como implementar |
|---|---|---|
| Melhor jogador | Tudo: impacto individual e coletivo, ações com e sem bola, comparado com os da mesma posição e com os companheiros, com bom senso | Painel de métricas por posição, cada uma comparada aos pares e aos companheiros do mesmo time; marcar quando um número isolado engana (ex.: G+A alto por bater pênalti, time que joga para ele) |
| Limite dos dados | Ações sem bola e passes por jogador não existem nas fontes abertas | Usar o que há (gols, assistências, chutes, faltas sofridas e cometidas, cartões, defesas, gols sofridos em campo, minutos, titular/reserva) e deixar claro o que falta |

## 5. Foco e visual

- Palmeiras sempre em primeiro (você é palmeirense), depois Flamengo (rival atual) e Corinthians (rival histórico e regional). É foco de curiosidade: a liga inteira continua analisada.
- Gráficos usam a cor característica de cada clube (Grêmio azul, Inter vermelho, Palmeiras verde...).

## Ordem de trabalho

1. Terminar a coleta e montar o banco com todas as competições.
2. Estudo da virada de temporada (quanto se repete de um ano para o outro e por quê).
3. Elo novo, por etapas, cada uma testada: literatura → peso por competição → margem com contexto → mando por clube e estádio → Elo de momento → ajuste bayesiano.
4. Modelo complexo lado a lado.
5. Jogadores: painel por posição, comparação com pares e companheiros.
