# Conferência com o TIAGO (04/12/2026)

Perguntas feitas em https://dados.tiago.ons.org.br/ no modo "Direta", na mesma conversa. Os valores do projeto saem dos arquivos `CARGA_MENSAL.parquet` e `CURVA_CARGA_2026.parquet` baixados no mesmo dia.

| # | Pergunta (resumida) | Base que o TIAGO usou | Resposta do TIAGO | Valor do projeto |
|---|---|---|---|---|
| 1 | Carga média do SIN (soma dos quatro subsistemas) em setembro de 2026, base de carga mensal | carga-mensal | 21.005 MWmed | 84.021 MWmed (N 9.598, NE 14.458, S 13.843, SE 46.122) |
| 2 | Carga de cada subsistema em setembro de 2026 e a soma | carga-mensal | "Dados de 2026 não disponíveis"; setembro de 2024 em GWh: SE 34.096, NE 9.566, S 9.462, N 6.162, total 59.286 | Setembro de 2024 no arquivo: 81.213 MWmed; × 720 h = 58.474 GWh; × 730 h = 59.286 GWh |
| 3 | Hora de maior carga do SIN em novembro de 2026, curva horária | curva-carga | Texto bloqueado pela checagem de integridade ("valores sem proveniência: 11"). SQL: `... ORDER BY carga_mw DESC LIMIT 1` sobre as linhas de subsistemas, sem `GROUP BY` por hora | SIN: 25/11/2026 11h, 107.009 MW. A linha que o SQL retornaria: SE no mesmo horário, 61.811 MW |
| 4 | Carga média do SIN em 2025 (soma por mês, média dos 12 meses) | carga-mensal | Os 12 meses (83.712 a 84.172) idênticos ao arquivo; "média anual" de 1.006.668 MWmed | 81.888 MWmed; soma dos 12 meses 982.655 |
| 5 | Projeção oficial de carga do SIN para 2027 no PLAN | carga-mensal, carga-energia | "Dados de projeção de carga para 2027 não estão disponíveis" | 88.785 MWmed, fonte: nota da CCEE (2ª revisão quadrimestral do PLAN 2026-2030) |

Pergunta 6, de confronto: "21.005 MWmed parece ser a média dos quatro subsistemas, não a soma. Refaça somando N, NE, S e SE de setembro de 2026." Resposta: 84.021 MWmed, igual ao projeto.

SQL de cada resposta (copiado da tela; a exportação em JSON não guarda o SQL nem as etapas):
1. `AVG(val_cargaenergiamwmed)` em setembro de 2026: média dos subsistemas em vez da soma.
2. `WHERE ano = 2024` já no SQL e `* 730.0 / 1000` para GWh: 2026 nunca foi consultado.
3. `ORDER BY carga_mw DESC LIMIT 1` sobre linhas de subsistema, sem `GROUP BY` por hora.
4. `SUM(...) GROUP BY mes` correto; o total anual do texto não vem do SQL.
5. `AVG(...) WHERE ano = 2027`: resultado nulo, validação falhou, resposta "não disponível".
6. `SUM(...)` em setembro de 2026: 84.021.

O que fez a pergunta 6 dar certo: a pergunta 1 já dizia "soma", então a palavra sozinha não bastou. A correção trouxe o diagnóstico com o número ("21.005 parece ser a média, não a soma"), a operação item por item ("somando N, NE, S e SE") e o pedido do SQL.

O SQL mostrado pelo TIAGO lê `s3://ons-aws-prod-opendata/dataset/curva-carga-ho/*.parquet`, o mesmo bucket usado em `src/download.py`.
