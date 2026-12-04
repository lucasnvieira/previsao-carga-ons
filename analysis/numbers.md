# Números do relatório

Gerado por `src/build_report.py`. Todo número citado no README e na página sai daqui.

## Dados
- Série mensal consolidada do SIN: 01/2003 a 09/2026 (285 meses).
- Nowcast pela curva horária: 10/2026 = 87.576 MWmed, 11/2026 = 89.719 MWmed.
- Crescimento na curva horária sobre o mesmo mês de 2025: 10/2026 6,6%, 11/2026 9,3%.
- Erro da estimativa pela curva horária nos meses comparáveis (01/2025 a 09/2026, 21 meses): média -1,6%, desvio 1,3 p.p.
- Diferença da curva horária para a carga mensal em 2025 e 2026: até 7,1% abaixo.
- Maio de 2023 sobre maio de 2022 (carga mensal): 8,0%; abril: -0,4%.
- Degrau da inclusão da MMGD (abril de 2023): 3,9% (erro padrão 2,2 p.p.).

## Meta e 2026
- Projeção oficial para 2027 (2ª Revisão Quadrimestral do PLAN 2026-2030 (ONS, EPE e CCEE)): 88.785 MWmed.
- Projeção oficial para 2026: 84.989 MWmed. Média oficial de jan a set de 2026: 83.897; realizado: 84.185 (0,3%).
- 2026 estimado (jan a set realizados, out e nov pelo nowcast, dez previsto): 85.323 MWmed.
- Crescimento implícito na meta sobre o 2026 estimado: 4,1%.

## Resposta (Média de 4 modelos, com nowcast)
- Carga média prevista para 2027: 88.751 MWmed (4,0% sobre 2026).
- Chance de passar de 88.785 MWmed: 49%.
- Faixa de 80% (P10 a P90): 86.254 a 91.320 MWmed.
- Sem o nowcast de outubro e novembro: 86.545 MWmed e chance de 13%.
- Degrau da MMGD um erro padrão menor: chance de 53%; maior: 45%.

## Backtest (origens em setembro de 2014 a 2024, 15 meses à frente)

| Modelo | MAPE mensal | Erro do ano seguinte (RMSE) | Viés anual | 2027 (MWmed) | Chance acima da meta | Sem nowcast |
|---|---|---|---|---|---|---|
| SARIMA airline | 2,27% | 2,21% | 0,04% | 89.805 | 70% | 23% |
| Média de 4 modelos | 2,30% | 2,25% | -0,07% | 88.751 | 49% | 13% |
| SARIMAX (melhor AIC) | 2,33% | 2,28% | 0,45% | 88.715 | 49% | 17% |
| Chronos-2 | 2,34% | 2,34% | -0,35% | 88.102 | 37% | 12% |
| Chronos-Bolt | 2,44% | 2,45% | -0,44% | 88.382 | 43% | 6% |
| LightGBM | 3,19% | 2,96% | 1,84% | 89.128 | 55% | 38% |
| Ingênuo sazonal | 3,59% | 3,68% | -2,76% | 84.927 | 11% | 6% |
| Ingênuo com crescimento | 4,06% | 4,54% | 0,36% | 88.792 | 50% | 32% |

- Cobertura do intervalo de 80% do SARIMA airline nos meses do backtest: 91%.
- Erro do ano seguinte da Média de 4 modelos, por ano: 2015 -3,12%, 2016 2,39%, 2017 0,91%, 2018 1,12%, 2019 -0,28%, 2020 2,43%, 2021 -0,19%, 2022 2,48%, 2023 -2,89%, 2024 -4,17%, 2025 0,53%.
