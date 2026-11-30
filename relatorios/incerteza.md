# Incerteza

Gerado por `scripts/incerteza.py`.

## 1. Quanto a força de cada clube é incerta (Elo v2)

30 conjuntos de parâmetros sorteados da faixa bayesiana (K de 7 a 16, regressão de 4% a 37%, pesos de copa e estaduais).
Elo na mesma referência (média da Série A 2026 = 1500), com faixa de 90%:

| clube         |   pontos |   Elo central |   faixa (de) |   faixa (até) |   largura |
|:--------------|---------:|--------------:|-------------:|--------------:|----------:|
| Flamengo      |       81 |          1672 |         1646 |          1697 |        51 |
| Palmeiras     |       74 |          1635 |         1618 |          1649 |        31 |
| Cruzeiro      |       69 |          1587 |         1566 |          1601 |        35 |
| Fluminense    |       63 |          1560 |         1549 |          1566 |        18 |
| Athletico-PR  |       57 |          1489 |         1487 |          1493 |         7 |
| Bahia         |       57 |          1514 |         1508 |          1517 |         8 |
| Santos        |       53 |          1503 |         1495 |          1513 |        18 |
| Atletico-MG   |       52 |          1497 |         1493 |          1505 |        12 |
| Bragantino    |       50 |          1481 |         1473 |          1488 |        15 |
| Vasco         |       50 |          1514 |         1494 |          1535 |        41 |
| Sao Paulo     |       48 |          1489 |         1482 |          1498 |        17 |
| Coritiba      |       46 |          1431 |         1417 |          1443 |        27 |
| Vitoria       |       44 |          1454 |         1446 |          1460 |        14 |
| Corinthians   |       44 |          1500 |         1491 |          1512 |        21 |
| Mirassol      |       44 |          1481 |         1474 |          1486 |        11 |
| Botafogo-RJ   |       43 |          1477 |         1460 |          1498 |        38 |
| Internacional |       41 |          1475 |         1461 |          1490 |        29 |
| Gremio        |       41 |          1495 |         1486 |          1507 |        20 |
| Remo          |       32 |          1394 |         1376 |          1409 |        33 |
| Chapecoense   |       24 |          1352 |         1335 |          1373 |        37 |

A faixa típica é de ±10 pontos de Elo. A ordem dos clubes quase não muda; o que muda é a distância entre eles.

## 2. A simulação com essa incerteza

Probabilidade central e, entre parênteses, a faixa de 90% entre os 30 conjuntos (só quando passa de 2 pontos percentuais):

| clube         | titulo   | top4   | top6   | rebaixamento   |
|:--------------|:---------|:-------|:-------|:---------------|
| Flamengo      | 100%     | 100%   | 100%   | 0%             |
| Palmeiras     | 0%       | 100%   | 100%   | 0%             |
| Cruzeiro      | 0%       | 100%   | 100%   | 0%             |
| Fluminense    | 0%       | 100%   | 100%   | 0%             |
| Athletico-PR  | 0%       | 0%     | 100%   | 0%             |
| Bahia         | 0%       | 0%     | 100%   | 0%             |
| Santos        | 0%       | 0%     | 0%     | 0%             |
| Atletico-MG   | 0%       | 0%     | 0%     | 0%             |
| Bragantino    | 0%       | 0%     | 0%     | 0%             |
| Vasco         | 0%       | 0%     | 0%     | 0%             |
| Sao Paulo     | 0%       | 0%     | 0%     | 0%             |
| Coritiba      | 0%       | 0%     | 0%     | 0%             |
| Vitoria       | 0%       | 0%     | 0%     | 0%             |
| Corinthians   | 0%       | 0%     | 0%     | 0%             |
| Mirassol      | 0%       | 0%     | 0%     | 10% (8%–12%)   |
| Botafogo-RJ   | 0%       | 0%     | 0%     | 43% (42%–47%)  |
| Internacional | 0%       | 0%     | 0%     | 88% (85%–89%)  |
| Gremio        | 0%       | 0%     | 0%     | 59% (56%–61%)  |
| Remo          | 0%       | 0%     | 0%     | 100%           |
| Chapecoense   | 0%       | 0%     | 0%     | 100%           |

## 3. A tabela tem empates técnicos

Com o acaso de cerca de ±10 pontos percentuais na diferença de aproveitamento entre dois clubes nesta altura do campeonato,
a campanha de cada clube é compatível com esta faixa de posições (a força real pode estar em qualquer ponto dela):

|   posicao | clube         |   pontos | posição compatível com a campanha   |
|----------:|:--------------|---------:|:------------------------------------|
|         1 | Flamengo      |       81 | 1º a 2º                             |
|         2 | Palmeiras     |       74 | 1º a 3º                             |
|         3 | Cruzeiro      |       69 | 2º a 4º                             |
|         4 | Fluminense    |       63 | 3º a 7º                             |
|         5 | Athletico-PR  |       57 | 4º a 11º                            |
|         6 | Bahia         |       57 | 4º a 11º                            |
|         7 | Santos        |       53 | 4º a 16º                            |
|         8 | Atletico-MG   |       52 | 5º a 16º                            |
|         9 | Bragantino    |       50 | 5º a 18º                            |
|        10 | Vasco         |       50 | 5º a 18º                            |
|        11 | Sao Paulo     |       48 | 5º a 18º                            |
|        12 | Coritiba      |       46 | 7º a 18º                            |
|        13 | Vitoria       |       44 | 7º a 18º                            |
|        14 | Corinthians   |       44 | 7º a 18º                            |
|        15 | Mirassol      |       44 | 7º a 18º                            |
|        16 | Botafogo-RJ   |       43 | 7º a 18º                            |
|        17 | Internacional |       41 | 9º a 19º                            |
|        18 | Gremio        |       41 | 9º a 19º                            |
|        19 | Remo          |       32 | 17º a 20º                           |
|        20 | Chapecoense   |       24 | 19º a 20º                           |

## Recomendação de como mostrar

- **Probabilidades da simulação:** número central, e a faixa só quando ela muda a leitura (largura de 5 pontos ou mais).
  A sorte dos jogos já está no número; a faixa mostra o que vem da incerteza do modelo.
- **Elo:** faixa sempre que comparar dois clubes próximos; em rankings, agrupar quem está dentro da mesma faixa.
- **Tabela e rankings de jogadores:** marcar "empate técnico" quando a diferença está dentro do acaso, como no impacto em campo.
