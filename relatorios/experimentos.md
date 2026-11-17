# Experimentos de modelo

Gerado por `scripts/experimentos.py`. Teste: 2016–2025, walk-forward (cada temporada prevista só com o passado). Menor é melhor.

|                                      |   log loss |    RPS | por temporada vence o Elo   |
|:-------------------------------------|-----------:|-------:|:----------------------------|
| Elo atual                            |     1.0207 | 0.2076 | 0/10                        |
| Ataque/defesa (gols)                 |     1.0211 | 0.2079 | 5/10                        |
| Ataque/defesa (gols + chutes, w=0.5) |     1.0205 | 0.2077 | 5/10                        |
| Combinação (100% Elo)                |     1.0207 | 0.2076 | 0/10                        |
| Elo + escalação                      |     1.019  | 0.207  | 7/10                        |
| Elo + escalação + distância          |     1.0192 | 0.2071 | 8/10                        |
| Elo + escalação + distância + região |     1.0196 | 0.2071 | 7/10                        |
| Elo + escalação + calendário         |     1.0195 | 0.2072 | 6/10                        |
| Elo + escalação + nada em jogo       |     1.0194 | 0.2071 | 8/10                        |
| Mercado (odds)                       |     0.9979 | 0.2005 | –                           |

## Log

- Ataque/defesa por gols: melhor em 2006–2015 alfa=0.02, regressão=0.2, entrante=-0.15 (log loss de ajuste 1.0193). Vizinhos: [(1.0195, 0.02, 0.4, -0.15), (1.0195, 0.02, 0.2, -0.08), (1.0195, 0.03, 0.2, -0.15)]
- Chutes no alvo: log loss de ajuste 2011–2015 por peso w: [(0, 1.0214), (0.25, 1.0205), (0.5, 1.0204), (0.75, 1.0218), (1.0, 1.0248)]; escolhido w=0.5
- Combinação: peso do Elo escolhido em 2014–2015 = 1.0
- Escalação: índice disponível em 99% dos jogos de teste; coeficientes do mandante [intercepto, Elo, índice próprio, índice rival] em 2016 e 2025: [0.415, 1.4, 0.029, -0.011], [0.286, 1.391, 0.009, -0.018]
- Distância: coeficiente (por 1.000 km) nos gols do mandante +0.003, do visitante -0.003
- Região do mandante (N/NE, S vs. Sudeste/Centro-Oeste), gols do mandante: [-0.019, -0.014], do visitante: [-0.005, -0.046]
- Calendário, gols do mandante [descanso próprio, descanso rival, jogos 14d próprio, rival, outra em 3d próprio, rival]: [-0.009, -0.011, -0.001, -0.031, -0.033, -0.051]; com outra competição em 3 dias: 5% dos mandantes
- Sem nada em jogo: 1.2% dos mandantes e 1.2% dos visitantes no teste; gols do mandante [próprio, rival]: [0.132, 0.009], do visitante: [-0.04, 0.13]

Parâmetros escolhidos: `{"alfa": 0.02, "regressao": 0.2, "entrante": -0.15, "w": 0.5, "peso_elo": 1.0}`

## Conclusão

- Só a **força da escalação** melhora o Elo de forma consistente (7/10 temporadas). Ela usa os titulares, públicos ~1h antes do jogo, como as odds de fechamento; serve para previsão pré-jogo, não para simular rodadas futuras (lá a escalação é desconhecida).
- Distância de viagem, região, calendário (com Copa do Brasil, Libertadores e Sul-Americana), ataque/defesa por gols, chutes no alvo e "nada em jogo" não melhoram o teste. Os resultados negativos ficam registrados acima.
- A distância até o mercado (~0,02 de log loss) se concentra nos jogos em que o Elo e as odds discordam mais de 10 pontos percentuais, e não no início da temporada nem nos jogos de promovidos.

## O que a literatura considera (pesquisa de 17/11/2026)

| Fator | Evidência | Resultado aqui |
|---|---|---|
| Distância de viagem | Um dos maiores efeitos em 61 mil jogos europeus ([Settembre et al., JSA 2024](https://sage.cnpereading.com/doi/10.3233/JSA-240745)); no Brasileirão 2003–07 a distância do visitante pesava e o mando era maior no N/NE/S ([RBF](https://rbf.ufv.br/index.php/RBFutebol/article/view/6)) | Efeito ~0 em 2013–2025 |
| Mando em queda | Brasileirão 2003–2023, queda contínua; menor sem público em 2020 ([Journal of Human Kinetics 2022](https://doi.org/10.2478/hukin-2022-0047)) | Mando medido nos dados (Elo) |
| Descanso, sequência, rodízio, tempo do técnico | Efeitos menores no mesmo estudo europeu | Rodízio ajuda; descanso não |
| Valor de mercado do elenco | ~ tão bom quanto as odds em seleções ([Peeters 2018](https://thesis.eur.nl/pub/34476/MA-Thesis-Frank-Peschier-359484.pdf)), mas não supera o Elo em clubes ([arXiv 2411.09085](https://arxiv.org/html/2411.09085v1)) | Não testado: o dump do Transfermarkt cobre pouco antes de 2020 |
| Pi-ratings, Dixon-Coles com peso no tempo, XGBoost sobre ratings | Melhores modelos do Soccer Prediction Challenge 2017 (RPS ~0,205–0,208) ([Berrar et al.](https://link.springer.com/article/10.1007/s10994-018-5763-8); [penaltyblog](https://penaltyblog.readthedocs.io/en/latest/models/overview.html)) | Ataque/defesa dinâmico ≈ Elo; nosso RPS 0,207 |
| Altitude | +1,1 p.p. de vitória do mandante por 100 m de diferença (Europa) | Irrelevante na Série A |
