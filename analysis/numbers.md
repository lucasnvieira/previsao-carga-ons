# Números do relatório

Gerado por `src/build_report.py`. Todo número citado no README e na página sai daqui.

## Dados
- Série mensal consolidada do SIN: 01/2003 a 09/2026 (285 meses).
- Nowcast pela curva horária: 10/2026 = 87.576 MWmed, 11/2026 = 89.706 MWmed.
- Crescimento na curva horária sobre o mesmo mês de 2025: 10/2026 6,6%, 11/2026 9,3%.
- Erro da estimativa pela curva horária nos meses comparáveis (01/2025 a 09/2026, 21 meses): média -1,6%, desvio 1,3 p.p.
- Diferença da curva horária para a carga mensal em 2025 e 2026: até 7,1% abaixo.
- Maio de 2023 sobre maio de 2022 (carga mensal): 8,0%; abril: -0,4%.
- Degrau da inclusão da MMGD (abril de 2023): 3,6% (erro padrão 2,1 p.p.).
- Médias de vários meses (anos, jan a set) ponderadas pelas horas de cada mês, como na projeção oficial: com os meses oficiais, dá 84.989 MWmed em 2026 e 88.785 em 2027 (média simples: 85.017 e 88.818).

## Meta e 2026
- Projeção oficial para 2027 (2ª Revisão Quadrimestral do PLAN 2026-2030 (ONS, EPE e CCEE)): 88.785 MWmed.
- Projeção oficial para 2026: 84.989 MWmed. Média oficial de jan a set de 2026: 83.849; realizado: 84.147 (0,4%).
- 2026 estimado (jan a set realizados, out e nov pelo nowcast, dez previsto): 85.301 MWmed.
- Crescimento implícito na meta sobre o 2026 estimado: 4,1%.

## Resposta (Média de 4 modelos, com nowcast)
- Carga média prevista para 2027: 88.741 MWmed (4,0% sobre 2026).
- Chance de passar de 88.785 MWmed: 49%.
- Faixa de 80% (P10 a P90): 86.227 a 91.329 MWmed.
- Sem o nowcast de outubro e novembro: 86.536 MWmed e chance de 13%.
- Degrau da MMGD um erro padrão menor: chance de 53%; maior: 45%.

## Backtest (origens em setembro de 2014 a 2024, 15 meses à frente)

| Modelo | MAPE mensal | Erro do ano seguinte (RMSE) | Viés anual | 2027 (MWmed) | Chance acima da meta | Sem nowcast |
|---|---|---|---|---|---|---|
| SARIMA airline | 2,28% | 2,24% | 0,03% | 89.788 | 69% | 23% |
| SARIMAX (melhor AIC) | 2,36% | 2,26% | 0,42% | 88.716 | 49% | 17% |
| Média de 4 modelos | 2,32% | 2,27% | -0,09% | 88.741 | 49% | 13% |
| Chronos-2 | 2,36% | 2,37% | -0,36% | 88.075 | 37% | 12% |
| Chronos-Bolt | 2,46% | 2,48% | -0,45% | 88.385 | 43% | 7% |
| LightGBM | 3,21% | 2,97% | 1,89% | 89.551 | 62% | 43% |
| Ingênuo sazonal | 3,62% | 3,73% | -2,80% | 84.897 | 11% | 6% |
| Ingênuo com crescimento | 4,09% | 4,60% | 0,36% | 88.765 | 50% | 32% |

- Cobertura do intervalo de 80% do SARIMA airline nos meses do backtest: 91%.
- Erro do ano seguinte da Média de 4 modelos, por ano: 2015 -3,12%, 2016 2,34%, 2017 0,93%, 2018 1,23%, 2019 -0,26%, 2020 2,30%, 2021 -0,19%, 2022 2,48%, 2023 -3,08%, 2024 -4,19%, 2025 0,61%.
