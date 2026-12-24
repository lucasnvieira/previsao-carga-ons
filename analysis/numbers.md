# Números do relatório

Gerado por `src/build_report.py`. Todo número citado no README e na página sai daqui.

## Dados
- Série mensal consolidada do SIN: 01/2003 a 09/2026 (285 meses).
- Nowcast pela curva horária: 10/2026 = 87.576 MWmed, 11/2026 = 89.706 MWmed.
- Crescimento na curva horária sobre o mesmo mês de 2025: 10/2026 6,6%, 11/2026 9,3%.
- Erro da estimativa pela curva horária nos meses comparáveis (01/2025 a 09/2026, 21 meses): média -1,6%, desvio 1,3 p.p.
- Diferença da curva horária para a carga mensal em 2025 e 2026: até 7,1% abaixo.
- Maio de 2023 sobre maio de 2022 (carga mensal): 8,0%; abril: -0,4%.
- Degrau da inclusão da MMGD (abril de 2023): 5,3% (erro padrão 3,5 p.p.), com o ajuste levado até convergir.
- Médias de vários meses (anos, jan a set) ponderadas pelas horas de cada mês, como na projeção oficial: com os meses oficiais, dá 84.989 MWmed em 2026 e 88.785 em 2027 (média simples: 85.017 e 88.818).

## Meta e 2026
- Projeção oficial para 2027 (2ª Revisão Quadrimestral do PLAN 2026-2030 (ONS, EPE e CCEE)): 88.785 MWmed.
- Projeção oficial para 2026: 84.989 MWmed. Média oficial de jan a set de 2026: 83.849; realizado: 84.147 (0,4%).
- 2026 estimado (jan a set realizados, out e nov pelo nowcast, dez previsto): 85.296 MWmed.
- Crescimento implícito na meta sobre o 2026 estimado: 4,1%.

## Resposta (Média de 4 modelos, com nowcast)
- Carga média prevista para 2027: 88.567 MWmed (3,8% sobre 2026).
- Chance de passar de 88.785 MWmed: 45%.
- Faixa de 80% (P10 a P90): 86.209 a 90.991 MWmed.
- Sem o nowcast de outubro e novembro: 86.406 MWmed e chance de 10%.
- Degrau da MMGD um erro padrão menor: chance de 53%; maior: 40%.
- Com o degrau de 3,9% da primeira versão (ajuste parado antes de convergir): 88.713 MWmed e chance de 48%.

## Backtest (origens em setembro de 2014 a 2024, 15 meses à frente)

| Modelo | MAPE mensal | Erro do ano seguinte (RMSE) | Viés anual | 2027 (MWmed) | Chance acima da meta | Sem nowcast |
|---|---|---|---|---|---|---|
| SARIMA airline | 2,21% | 2,12% | 0,10% | 89.651 | 68% | 20% |
| Média de 4 modelos | 2,21% | 2,13% | 0,03% | 88.567 | 45% | 10% |
| Chronos-2 | 2,24% | 2,19% | -0,27% | 87.973 | 34% | 9% |
| SARIMAX (melhor AIC) | 2,26% | 2,24% | 0,60% | 88.475 | 44% | 15% |
| Chronos-Bolt | 2,35% | 2,29% | -0,31% | 88.171 | 38% | 4% |
| LightGBM | 3,09% | 2,89% | 1,99% | 89.284 | 58% | 48% |
| Ingênuo sazonal | 3,46% | 3,46% | -2,62% | 84.897 | 9% | 5% |
| Ingênuo com crescimento | 3,89% | 4,32% | 0,35% | 88.765 | 50% | 31% |

- Cobertura do intervalo de 80% do SARIMA airline nos meses do backtest: 91%.
- Anos do backtest em que a carga superou a previsão da Média de 4 modelos em pelo menos 0,25%, a margem até a meta: 4 de 11, ou 36% (2015, 2019, 2023, 2024).
- Cobertura da faixa mensal de 80% da Média de 4 modelos, com cada origem julgada pelos erros das outras: 78% dos meses. Pior origem: 09/2023, com 4 de 15 meses dentro.
- Erro do ano seguinte da Média de 4 modelos, por ano: 2015 -3,14%, 2016 2,38%, 2017 1,15%, 2018 1,10%, 2019 -0,26%, 2020 2,42%, 2021 -0,17%, 2022 2,46%, 2023 -1,94%, 2024 -3,99%, 2025 0,32%.
