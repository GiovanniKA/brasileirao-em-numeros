# Destaques e fora da curva, 2016–2026

Gerado por `scripts/destaques.py` com escalações e estatísticas individuais da ESPN. Clubes em foco: Palmeiras, Flamengo e Corinthians.

## 1. Os melhores por função, 2016–2026

`aj.` = taxa puxada para a média da posição (quem jogou pouco fica perto da média). Mínimo de 5.000 minutos.

### Atacantes: gols + assistências por 90

| nome              | clubes                  |   jogos |   minutos |   gols |   assist |   ga90 |   ga90_aj |
|:------------------|:------------------------|--------:|----------:|-------:|---------:|-------:|----------:|
| Pedro             | Flamengo, Fluminense    |     242 |     14809 |    105 |       29 |   0.81 |      0.79 |
| Gabriel Barbosa   | Flamengo, Santos        |     251 |     17369 |    116 |       29 |   0.75 |      0.74 |
| Hulk              | Atletico-MG, Fluminense |     181 |     14380 |     71 |       39 |   0.69 |      0.67 |
| Vitor Roque       | Palmeiras, Athletico-PR |     109 |      6264 |     38 |       10 |   0.69 |      0.66 |
| Alerrando         | Bragantino, Vitoria     |     152 |      7721 |     38 |       16 |   0.63 |      0.61 |
| José Manuel López | Palmeiras               |     133 |      7636 |     39 |       11 |   0.59 |      0.57 |
| Kaio Jorge        | Cruzeiro, Santos        |     120 |      8909 |     43 |       15 |   0.59 |      0.57 |
| Jonathan Calleri  | Sao Paulo               |     137 |     10025 |     52 |       10 |   0.56 |      0.55 |
| Ytalo             | Bragantino, Sao Paulo   |      84 |      5492 |     21 |       13 |   0.56 |      0.54 |
| Tiquinho Soares   | Botafogo-RJ, Santos     |     120 |      7201 |     32 |       12 |   0.55 |      0.54 |

### Meio-campos: gols + assistências por 90

| nome                   | clubes                    |   jogos |   minutos |   gols |   assist |   ga90 |   ga90_aj |
|:-----------------------|:--------------------------|--------:|----------:|-------:|---------:|-------:|----------:|
| Giorgian de Arrascaeta | Flamengo, Cruzeiro        |     259 |     18311 |     77 |       85 |   0.8  |      0.77 |
| Marinho                | Santos, Fortaleza         |     229 |     13990 |     55 |       31 |   0.55 |      0.53 |
| Diego Souza            | Sport, Gremio             |     181 |     14231 |     67 |       18 |   0.54 |      0.52 |
| Bruno Henrique         | Flamengo, Santos          |     271 |     18085 |     69 |       38 |   0.53 |      0.52 |
| Raphael Veiga          | Palmeiras, Athletico-PR   |     244 |     15865 |     60 |       34 |   0.53 |      0.52 |
| Michael Delgado        | Flamengo, Goias           |     116 |      6997 |     29 |       14 |   0.55 |      0.52 |
| Jefferson Savarino     | Botafogo-RJ, Atletico-MG  |     135 |      9107 |     34 |       20 |   0.53 |      0.51 |
| Dudu                   | Palmeiras, Atletico-MG    |     259 |     18090 |     49 |       55 |   0.52 |      0.5  |
| David Terans           | Athletico-PR, Atletico-MG |      96 |      5047 |     19 |       12 |   0.55 |      0.5  |
| Vitinho                | Flamengo, Internacional   |     171 |      9141 |     22 |       30 |   0.51 |      0.49 |

### Defensores: gols sofridos pelo time com ele em campo, menos sem ele (mesmas temporadas)

Negativo = o time sofre menos com ele. É métrica de time: mede contexto (parceiros, goleiro, técnico) tanto quanto o jogador.

| nome               | clubes                  |   minutos |   gs90_com |   dif |   dif_aj |
|:-------------------|:------------------------|----------:|-----------:|------:|---------:|
| Lucas Fonseca      | Bahia                   |     10093 |       1.06 | -0.84 |    -0.67 |
| Jeferson           | Ponte Preta, Vitoria    |      5923 |       1.25 | -0.78 |    -0.54 |
| Lucas Villalba     | Cruzeiro                |      5597 |       0.82 | -0.74 |    -0.5  |
| William            | Cruzeiro, Internacional |     11972 |       0.89 | -0.54 |    -0.44 |
| Messias            | America-MG, Ceara       |     11276 |       1.12 | -0.54 |    -0.44 |
| Aderlan Silva      | Bragantino, America-MG  |     12210 |       1.15 | -0.52 |    -0.43 |
| Fabrício Bruno     | Cruzeiro, Flamengo      |     20746 |       0.99 | -0.46 |    -0.41 |
| Sabino             | Sao Paulo, Coritiba     |      7834 |       1.09 | -0.54 |    -0.4  |
| Alexander Bernabei | Internacional           |      7037 |       1.15 | -0.5  |    -0.36 |
| Matheus Alexandre  | Cuiaba, Coritiba        |      8889 |       1.33 | -0.46 |    -0.35 |

### Goleiros: gols evitados (defesas acima do esperado)

Só temporadas com defesas completas na ESPN (2016, 2017, 2018, 2019, 2023, 2024, 2025, 2026). A liga defende 72% dos chutes no gol.

| nome          | clubes                     |   minutos |   chutes_gol |   pct_def |   evitados |   evitados90 |
|:--------------|:---------------------------|----------:|-------------:|----------:|-----------:|-------------:|
| Weverton      | Palmeiras, Athletico-PR    |     22455 |          958 |      76.3 |       39.4 |         0.16 |
| Cássio        | Corinthians, Cruzeiro      |     19242 |          895 |      76.2 |       34.4 |         0.16 |
| Vanderlei     | Santos                     |     10519 |          512 |      78.3 |       33.6 |         0.29 |
| Walter        | Cuiaba, Mirassol           |     15364 |          772 |      76.2 |       30.6 |         0.18 |
| Santos        | Athletico-PR, Flamengo     |      9131 |          408 |      77.7 |       21.3 |         0.21 |
| João Ricardo  | Fortaleza, America-MG      |     14389 |          782 |      74.6 |       15.8 |         0.1  |
| John Victor   | Botafogo-RJ, Internacional |      5400 |          219 |      81.3 |       18.8 |         0.31 |
| Agustín Rossi | Flamengo                   |     11070 |          420 |      75   |       12.8 |         0.1  |

**Os que mais sofreram além do esperado:**

| nome       | clubes                 |   minutos |   chutes_gol |   pct_def |   evitados |   evitados90 |
|:-----------|:-----------------------|----------:|-------------:|----------:|-----------:|-------------:|
| Gabriel    | Juventude, Coritiba    |      8301 |          491 |      66.2 |      -31   |        -0.34 |
| Magrão     | Sport                  |      8295 |          413 |      65.9 |      -23.7 |        -0.26 |
| Jandrei    | Chapecoense, Juventude |     10170 |          454 |      67.2 |      -21.7 |        -0.19 |
| Léo Jardim | Vasco, Gremio          |     14049 |          742 |      69.9 |      -16.7 |        -0.11 |

### Seleção 2016–2026 do Palmeiras pelos números (3.000+ minutos pelo clube)

- **Goleiro:** Weverton
- **Defesa:** Joaquín Piquerez, Marcos Rocha, Murilo, Gustavo Gómez
- **Meio:** Gustavo Scarpa, Raphael Veiga, Dudu
- **Ataque:** Vitor Roque, Luiz Adriano, José Manuel López

### Seleção 2016–2026 do Flamengo pelos números (3.000+ minutos pelo clube)

- **Goleiro:** Agustín Rossi
- **Defesa:** Fabrício Bruno, Ayrton Lucas, Léo Pereira, Guillermo Varela
- **Meio:** Giorgian de Arrascaeta, Samuel Lino, Michael Delgado
- **Ataque:** Pedro, Gabriel Barbosa, Paolo Guerrero

### Seleção 2016–2026 do Corinthians pelos números (3.000+ minutos pelo clube)

- **Goleiro:** Cássio
- **Defesa:** Guilherme Arana, Matheus Bidu, Fábio Santos, Gil
- **Meio:** Róger Guedes, Rodrigo Garro, Clayson
- **Ataque:** Memphis Depay, Yuri Alberto, Jô

## 2. O melhor de cada função por temporada

Atacante e meio-campo: G+A/90 (mín. 1.200 min). Defensor: gols sofridos/90 com ele − sem ele (mín. 1.500 min). Goleiro: gols evitados (mín. 1.500 min). 2026 até a rodada atual.

|   temporada | Atacante                              | Meio-campo                              | Defensor                                  | Goleiro                          |
|------------:|:--------------------------------------|:----------------------------------------|:------------------------------------------|:---------------------------------|
|        2016 | Sassá (Botafogo-RJ, 0.83)             | Robinho (Atletico-MG, 0.84)             | Thiago Heleno (Athletico-PR, -1.04)       | Vanderlei (Santos, +14.3)        |
|        2017 | Fred (Atletico-MG, 0.68)              | Bruno Henrique (Santos, 0.68)           | Mádson (Vasco, -1.25)                     | Vanderlei (Santos, +16.6)        |
|        2018 | Deyverson (Palmeiras, 0.81)           | Dudu (Palmeiras, 0.76)                  | Jeferson (Vitoria, -1.33)                 | Santos (Athletico-PR, +10.0)     |
|        2019 | Gabriel Barbosa (Flamengo, 1.17)      | Giorgian de Arrascaeta (Flamengo, 1.33) | Lucas Fonseca (Bahia, -1.34)              | Santos (Athletico-PR, +9.3)      |
|        2020 | Thiago Galhardo (Internacional, 1.06) | Marinho (Santos, 1.01)                  | Aderlan Silva (Bragantino, -1.40)         | sem dados de defesas             |
|        2021 | Gabriel Barbosa (Flamengo, 1.15)      | Gustavo Scarpa (Palmeiras, 0.83)        | Uendel (Cuiaba, -1.02)                    | sem dados de defesas             |
|        2022 | Germán Cano (Fluminense, 0.84)        | Giorgian de Arrascaeta (Flamengo, 0.79) | Marllon (Cuiaba, -0.75)                   | sem dados de defesas             |
|        2023 | Luis Suárez (Gremio, 0.90)            | Jhon Arias (Fluminense, 0.60)           | Maguinho (Goias, -1.27)                   | Lucas Perri (Botafogo-RJ, +9.9)  |
|        2024 | Pedro (Flamengo, 0.87)                | Estêvão (Palmeiras, 0.94)               | Ramon (Cuiaba, -1.48)                     | João Ricardo (Fortaleza, +14.1)  |
|        2025 | Kaio Jorge (Cruzeiro, 1.00)           | Giorgian de Arrascaeta (Flamengo, 1.21) | Paulo Henrique (Vasco, -1.44)             | Cássio (Cruzeiro, +12.3)         |
|        2026 | Pedro (Flamengo, 0.83)                | Jorge Carrascal (Flamengo, 0.92)        | Alexander Bernabei (Internacional, -1.23) | Carlos Miguel (Palmeiras, +14.0) |

## 3. Fora da curva

### Finalização sem pênaltis: gols por chute no alvo (média da liga 27%, mín. 60 chutes no alvo)

`z` mede quantos desvios-padrão a conversão está acima do acaso; acima de 2 é raro por sorte.

| nome                   | clubes                |   no_alvo |   gols |   conv |   acima |   z |
|:-----------------------|:----------------------|----------:|-------:|-------:|--------:|----:|
| Pedro                  | Flamengo, Fluminense  |       222 |     93 |     42 |    33.6 | 5.1 |
| Renato Kayzer          | Vitoria, Athletico-PR |        77 |     36 |     47 |    15.4 | 4   |
| Jonathan Calleri       | Sao Paulo             |       105 |     46 |     44 |    17.9 | 4   |
| Diego Souza            | Sport, Gremio         |       134 |     56 |     42 |    20.2 | 3.9 |
| Giorgian de Arrascaeta | Flamengo, Cruzeiro    |       195 |     72 |     37 |    19.9 | 3.2 |
| Germán Cano            | Fluminense, Vasco     |       155 |     59 |     38 |    17.6 | 3.2 |
| Paulinho               | Atletico-MG, Vasco    |        75 |     32 |     43 |    11.9 | 3.1 |
| Luciano                | Sao Paulo, Fluminense |       195 |     71 |     36 |    18.9 | 3.1 |

**Os que mais desperdiçam:**

| nome           | clubes                   |   no_alvo |   gols |   conv |   acima |    z |
|:---------------|:-------------------------|----------:|-------:|-------:|--------:|-----:|
| Gustavo Scarpa | Palmeiras, Atletico-MG   |       179 |     24 |     13 |   -23.9 | -4   |
| Alisson        | Sao Paulo, Gremio        |       115 |     17 |     15 |   -13.8 | -2.9 |
| Tomás Cuello   | Athletico-PR, Bragantino |       101 |     15 |     15 |   -12   | -2.7 |
| Mateus Vital   | Corinthians, Cruzeiro    |        81 |     11 |     14 |   -10.7 | -2.7 |
| Rafael Sóbis   | Cruzeiro, Internacional  |        69 |     10 |     14 |    -8.5 | -2.3 |

### Super-reservas: gols + assistências por 90 vindo do banco (mín. 600 minutos como reserva)

| nome              | posicao    | clubes                 |   jogos |   minutos |   gols |   assist |   ga90 |
|:------------------|:-----------|:-----------------------|--------:|----------:|-------:|---------:|-------:|
| Pedro             | Atacante   | Flamengo, Fluminense   |      74 |      1404 |     13 |        5 |   1.15 |
| Pedro Henrique    | Meio-campo | Internacional, Ceara   |      45 |       983 |      8 |        4 |   1.1  |
| Nikão             | Meio-campo | Athletico-PR, Cruzeiro |      52 |      1341 |      7 |        8 |   1.01 |
| Élton             | Atacante   | Cuiaba, Ceara          |      25 |       678 |      7 |        0 |   0.93 |
| José Manuel López | Atacante   | Palmeiras              |      49 |      1101 |      9 |        2 |   0.9  |
| Marcos Paulo      | Meio-campo | Fluminense, Sao Paulo  |      26 |       611 |      3 |        3 |   0.88 |
| Everton           | Meio-campo | Flamengo, Gremio       |      74 |      1738 |      8 |        9 |   0.88 |
| Luciano           | Atacante   | Sao Paulo, Corinthians |      46 |      1242 |     10 |        2 |   0.87 |

### Indisciplina: cartões por 90 (vermelho vale 2; mín. 5.000 minutos)

| nome              | posicao    | clubes                 |   minutos |   amarelos |   vermelhos |   cartoes90 |   jogos_por_cartao |
|:------------------|:-----------|:-----------------------|----------:|-----------:|------------:|------------:|-------------------:|
| Felipe Melo       | Meio-campo | Palmeiras, Fluminense  |      9865 |         59 |           3 |        0.59 |                1.7 |
| Alexander Barboza | Defensor   | Botafogo-RJ, Palmeiras |      6252 |         33 |           4 |        0.59 |                1.7 |
| Jadsom            | Meio-campo | Bragantino, Cruzeiro   |      6698 |         40 |           1 |        0.56 |                1.8 |
| Richardson        | Meio-campo | Ceara                  |      5525 |         31 |           1 |        0.54 |                1.9 |
| Wálter Kannemann  | Defensor   | Gremio                 |     15255 |         77 |           7 |        0.54 |                1.9 |
| Edilson           | Defensor   | Gremio, Cruzeiro       |      7268 |         31 |           5 |        0.51 |                2   |
| Léo               | Defensor   | Athletico-PR, Coritiba |      6984 |         31 |           4 |        0.5  |                2   |
| Felipe            | Meio-campo | Fortaleza              |      8081 |         37 |           4 |        0.5  |                2   |

**Os mais limpos (defensores e meias):**

| nome             | posicao    | clubes                   |   minutos |   amarelos |   vermelhos |   cartoes90 |   jogos_por_cartao |
|:-----------------|:-----------|:-------------------------|----------:|-----------:|------------:|------------:|-------------------:|
| Franco Cristaldo | Meio-campo | Gremio                   |      5547 |          2 |           0 |        0.03 |               30.8 |
| Renato           | Meio-campo | Santos                   |      6151 |          3 |           0 |        0.04 |               22.8 |
| Camilo           | Meio-campo | Botafogo-RJ, Chapecoense |      5446 |          3 |           0 |        0.05 |               20.2 |
| Caio Henrique    | Defensor   | Fluminense, Parana       |      5130 |          3 |           0 |        0.05 |               19   |
| Mateus Vital     | Meio-campo | Corinthians, Cruzeiro    |     11251 |          8 |           0 |        0.06 |               15.6 |

### Temporadas extremas: G+A/90 numa temporada (mín. 1.500 min), em desvios-padrão da posição

| nome                   | posicao    | clubes      |   temporada |   minutos |   gols |   assist |   ga90 |   z |
|:-----------------------|:-----------|:------------|------------:|----------:|-------:|---------:|-------:|----:|
| Reinaldo               | Defensor   | Mirassol    |        2025 |      2893 |     13 |        6 |   0.59 | 5.8 |
| Giorgian de Arrascaeta | Meio-campo | Flamengo    |        2019 |      1829 |     13 |       14 |   1.33 | 5.7 |
| Giorgian de Arrascaeta | Meio-campo | Flamengo    |        2025 |      2371 |     18 |       14 |   1.21 | 5.1 |
| Thiago Carleto         | Defensor   | Coritiba    |        2017 |      1752 |      2 |        8 |   0.51 | 4.9 |
| Alex Telles            | Defensor   | Botafogo-RJ |        2025 |      1700 |      5 |        4 |   0.48 | 4.5 |
| Luan Cândido           | Defensor   | Bragantino  |        2022 |      2627 |     11 |        2 |   0.45 | 4.1 |
| Marinho                | Meio-campo | Santos      |        2020 |      2148 |     17 |        7 |   1.01 | 4   |
| Gabriel Barbosa        | Atacante   | Flamengo    |        2019 |      2547 |     25 |        8 |   1.17 | 3.8 |
| Luciano Juba           | Defensor   | Bahia       |        2026 |      2778 |     11 |        2 |   0.42 | 3.8 |
| Cuiabano               | Defensor   | Botafogo-RJ |        2025 |      1529 |      5 |        2 |   0.41 | 3.7 |

### Precoces: G+A/90 antes dos 20 anos (mín. 1.000 min)

| nome            | posicao    | clubes                |   minutos |   gols |   assist |   ga90 |
|:----------------|:-----------|:----------------------|----------:|-------:|---------:|-------:|
| Estêvão         | Meio-campo | Palmeiras             |      2962 |     13 |       12 |   0.76 |
| Yuri Alberto    | Atacante   | Internacional, Santos |      1605 |     10 |        2 |   0.67 |
| Gabriel Jesus   | Atacante   | Palmeiras             |      2319 |     12 |        5 |   0.66 |
| Vitor Roque     | Atacante   | Athletico-PR          |      3032 |     17 |        5 |   0.65 |
| Gabriel Veron   | Meio-campo | Palmeiras             |      1980 |      8 |        6 |   0.64 |
| Vinícius Júnior | Meio-campo | Flamengo              |      1678 |      7 |        4 |   0.59 |
| Endrick         | Atacante   | Palmeiras             |      2321 |     14 |        1 |   0.58 |
| Marcos Leonardo | Atacante   | Santos                |      4363 |     23 |        3 |   0.54 |

### Veteranos: G+A/90 a partir dos 34 anos (mín. 2.000 min)

| nome           | posicao    | clubes                  |   minutos |   gols |   assist |   ga90 |
|:---------------|:-----------|:------------------------|----------:|-------:|---------:|-------:|
| Luis Suárez    | Atacante   | Gremio                  |      2892 |     17 |       12 |   0.9  |
| Hulk           | Atacante   | Atletico-MG, Fluminense |     14380 |     71 |       39 |   0.69 |
| Maxi López     | Atacante   | Vasco                   |      2048 |      9 |        5 |   0.62 |
| Willian        | Atacante   | Palmeiras, Fluminense   |      2594 |     13 |        4 |   0.59 |
| Diego Souza    | Meio-campo | Gremio, Botafogo-RJ     |      5719 |     29 |        5 |   0.54 |
| Germán Cano    | Atacante   | Fluminense              |      8847 |     47 |        4 |   0.52 |
| Pablo Vegetti  | Atacante   | Vasco                   |      7124 |     36 |        4 |   0.51 |
| Paolo Guerrero | Atacante   | Internacional, Avai     |      3250 |     15 |        3 |   0.5  |

## 4. Habilidade ou sorte?

Para cada métrica, comparo o mesmo jogador nos anos pares e nos ímpares (2016–2026). Correlação perto de 1 = a métrica mede algo do jogador; perto de 0 = é quase tudo acaso, e os rankings dela devem ser lidos com cuidado.

| métrica                                         |   correlação anos pares x ímpares |   jogadores |
|:------------------------------------------------|----------------------------------:|------------:|
| Participação em gols por 90 (atacantes e meias) |                              0.8  |         260 |
| Cartões por 90                                  |                              0.66 |         501 |
| Conversão de chutes no alvo, sem pênaltis       |                              0.37 |          96 |
| Gols sofridos por 90 com o defensor em campo    |                              0.37 |         193 |
| % de defesas do goleiro                         |                              0.71 |          27 |

Leitura: participação em gols e cartões são traços do jogador. Conversão de finalização e gols sofridos com o defensor são metade habilidade, metade acaso e contexto (força do time, parceiros), então só desvios muito grandes (|z| ≥ 4) dizem algo sobre um finalizador. A % de defesas parece estável, mas com poucos goleiros testados por falta de dados.
