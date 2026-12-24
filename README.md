# Previsão da carga de energia do Brasil em 2027

**Pergunta:** a carga do Sistema Interligado Nacional (SIN) em 2027 vai passar da projeção oficial do planejamento? Com que chance, e quanto vale planejar?

Previsão da carga mensal do SIN com dados abertos do ONS, comparando oito modelos (ingênuos, SARIMA, SARIMAX, LightGBM, Chronos-Bolt, Chronos-2 e a média de quatro deles) num backtest de 11 anos, contra a projeção oficial de 88.785 MWmed para 2027 feita por ONS, EPE e CCEE.

[Relatório com os resultados](https://lucasnvieira.github.io/previsao-carga-ons/) · [English below](#english)

## O que encontrei

- **A projeção oficial é uma boa estimativa central.** A média de 4 modelos prevê 88.567 MWmed para 2027, 3,8% acima de 2026. A chance de a carga passar da projeção oficial (88.785 MWmed) é de **45%**, praticamente cara ou coroa.
- **Para cobrir 9 em cada 10 cenários, planejar até 90.991 MWmed**, 2,5% acima da meta. O cenário baixo, de 1 em 10, fica em 86.209 MWmed.
- **Os dois meses mais recentes mudam a resposta.** Só com a carga consolidada até setembro de 2026, a chance era de 10%. Outubro e novembro vieram 6,6% e 9,3% acima de 2025 na curva horária e levaram a chance para 45%.
- **A série tem uma quebra.** Desde 29/04/2023 o ONS inclui a micro e minigeração distribuída (MMGD) na carga. Estimei o degrau em 5,3% e ajustei a história. Com o degrau um erro padrão menor ou maior, a chance fica entre 40% e 53%; com os 3,9% da primeira versão, em que o ajuste parava antes de convergir, 48%.
- **Modelos simples bons ganham de modelos complexos.** No backtest, o SARIMA airline teve o menor erro da média do ano seguinte (2,12%), quase igual à média de 4 modelos (2,13%), ao Chronos-2 e ao SARIMAX. O LightGBM errou 2,89% e os ingênuos, de 3,46% a 4,32%.
- **O TIAGO lê os mesmos arquivos, mas erra agregações.** Em cinco perguntas ao assistente de IA do ONS, os valores lidos direto dos arquivos bateram, mas a soma entre subsistemas saiu errada em três de quatro casos (por exemplo, 21.005 MWmed em vez de 84.021 para setembro de 2026). Detalhes em [`analysis/tiago.md`](analysis/tiago.md).
- **2026 está no rumo da projeção.** De janeiro a setembro a carga realizada ficou 0,4% acima da projeção oficial para o período.

Todos os números saem de [`analysis/numbers.md`](analysis/numbers.md), gerado pelo próprio código.

## Como funciona

```
S3 do ONS (carga mensal + curva horária) → download.py → prepare.py (série do SIN, estimativa de out e nov)
    → backtest.py (origens em setembro de 2014 a 2024, 15 meses à frente)
    → forecast.py (2027, probabilidade, cenários, sensibilidade) → build_report.py (app/data.js e numbers.md)
```

| Arquivo | O que faz |
|---|---|
| `src/config.py` | Caminhos, URLs e a projeção oficial, com a fonte |
| `src/download.py` | Baixa a carga mensal e a curva horária do bucket público do ONS |
| `src/prepare.py` | Soma os subsistemas, descarta meses não publicados e estima os meses que só a curva horária cobre |
| `src/models.py` | Calendário (dias úteis com feriados, covid), degrau da MMGD e os modelos |
| `src/backtest.py` | Backtest com origem móvel e resumo dos erros |
| `src/forecast.py` | Previsão final, chance de passar da meta e sensibilidade ao degrau |
| `src/build_report.py` | Gera os números do relatório |

## Decisões sobre os dados

- **Carga mensal como série principal.** A curva horária fica até 7,1% abaixo da carga mensal em 2025 e 2026. A carga mensal tem a mesma definição da projeção oficial (janeiro de 2026: 84.817 MWmed na série, 84.715 na projeção).
- **Outubro e novembro de 2026 pela curva horária.** O mesmo mês de 2025 vezes o crescimento da curva horária. Nos 21 meses comparáveis de 2025 e 2026, essa estimativa errou em média 1,6% para baixo.
- **Degrau da MMGD.** Estimado num modelo do crescimento anual, onde a inclusão aparece como um salto nos 12 meses seguintes. A história anterior foi elevada em 5,3% para ficar na definição atual. O ajuste vai até convergir, para dar o mesmo valor em qualquer computador.
- **Média do ano ponderada pelas horas.** Como na projeção oficial, cada mês pesa pelas horas que tem. Com os meses da própria projeção, essa conta dá os 84.989 MWmed de 2026 e os 88.785 de 2027 (a média simples daria 85.017 e 88.818).
- **Início em 2003.** 2001 e 2002 tiveram racionamento de energia, outro regime de consumo.
- **Probabilidade pelo erro do backtest.** A incerteza da previsão anual é o RMSE do erro da média do ano seguinte no backtest (2,13% para a média de 4 modelos).

## Outras formas de consultar os dados

O código baixa os arquivos direto do S3 do ONS, para que o resultado seja reproduzível. Os mesmos dados estão no [portal de dados abertos do ONS](https://dados.ons.org.br), com API, e no [TIAGO](https://dados.tiago.ons.org.br/), o assistente de IA do ONS que responde em linguagem natural e atende agentes por MCP. A seção 07 do relatório compara respostas do TIAGO com os números deste projeto.

## Como rodar

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./run_all.sh                 # cerca de 5 minutos em CPU; baixa os pesos do Chronos na primeira vez
./run_all.sh --skip-chronos  # verificação rápida, sem os modelos Chronos
pip install pytest
python -m pytest -q          # testes do código, com dados sintéticos, sem rede e sem Chronos
git config core.hooksPath .githooks  # opcional: roda os mesmos testes antes de cada push
```

Por padrão, a execução usa o corte da rodada publicada (arquivos de 18/12/2026: carga consolidada até setembro e curva horária até novembro de 2026), então os números se repetem mesmo com arquivos mais novos. Se o ONS revisar algum mês antes do corte, o `prepare.py` avisa. Para uma rodada nova, `ONS_CUTOFF=latest ./run_all.sh` usa todos os meses baixados e mostra os valores para o `CUTOFF` de `src/config.py`. O `requirements.txt` fixa as versões da rodada publicada (Python 3.12 ou mais novo).

O GitHub Actions roda os testes, baixa os dados mais recentes e faz o backtest sem o Chronos a cada push, e publica o relatório da pasta `app/` no GitHub Pages.

## Camada Gold e métricas

A pasta [`dbt/`](dbt) monta os mesmos dados em tabelas Gold no DuckDB, com contrato, descrição e regra de agregação por coluna, e define métricas no MetricFlow: somar entre subsistemas, tirar a média ao longo do tempo. A previsão não depende dela.

```bash
pip install -r requirements-dbt.txt
python agent_eval/prepare.py                 # baixa os dados, monta a Gold e confere o gabarito
python -m pytest -q tests/test_dbt_gold.py   # dados sintéticos: recoloca 13 erros e exige que o build falhe em cada um
```

Os testes com dados sintéticos rodam no GitHub Actions quando a Gold muda. A pasta [`agent_eval/`](agent_eval) guarda um teste pequeno: um agente responde melhor com a Gold ou com as métricas do que com os arquivos do ONS? Nas dez perguntas do piloto, houve empate.

## Monitoramento (protótipo)

A pasta [`grafana/`](grafana) tem um painel local no Grafana, que lê as mesmas tabelas Gold: carga hora a hora, comparação com o mesmo período de 2025, projeção oficial do mês e três alertas. O painel existe em português e em inglês, e o relatório mostra uma captura de cada um. Não há link público.

## Dados e licença

Dados do [ONS](https://dados.ons.org.br) sob licença [CC-BY](http://www.opendefinition.org/licenses/cc-by). Alterações feitas: soma dos subsistemas, médias mensais da curva horária e ajuste da quebra de abril de 2023. Projeção oficial: [Previsões mensais de energia com MMGD, 2ª Revisão Quadrimestral do PLAN 2026-2030](https://www.ccee.org.br/documents/80415/35709994/2Rev%20PLAN%202026-2030%20%E2%80%93%20Previs%C3%B5es%20mensais%20de%20energia%20com%20MMGD%20(site)_VF.pdf/18f81be2-f445-f531-cfb5-55c34984fb2b) (ONS, EPE e CCEE). Os dados são baixados na execução e não ficam no repositório. Código sob licença MIT. Este projeto não tem vínculo com o ONS, a EPE ou a CCEE.

## Contexto

Em 2026 fiz um projeto de previsão de receita num curso da Udacity, com oito modelos de ARIMA a N-BEATS e Chronos contra uma meta. Aqui apliquei a mesma abordagem a uma série pública brasileira, com uma meta oficial e um backtest mais longo.

## Limitações e próximos passos

- Os modelos usam só a própria série e o calendário. Temperatura, atividade econômica, data centers e geração distribuída ficam de fora; o Chronos-2 aceita covariáveis e é o próximo teste.
- O ajuste da MMGD supõe um degrau constante, mas a geração distribuída cresceu aos poucos desde 2015.
- A probabilidade vem de 11 anos de backtest, uma amostra pequena, e supõe erros normais. Pelos erros observados, seriam 4 de 11 anos (36%) em vez de 45%.
- A faixa mensal de 80% conteve 78% dos meses do backtest, mas só 4 de 15 na previsão feita em setembro de 2023, quando a carga acelerou.

## Uso de IA

Usei o Claude Code (Anthropic) como ferramenta neste projeto, para escrever o código e revisar o texto. Eu defini o tema e a pergunta, orientei o trabalho e revisei os resultados.

---

## English

**Question:** will the load of Brazil's National Interconnected System (SIN) in 2027 exceed the official planning projection? How likely is it, and how much should planners prepare for?

A monthly load forecast with ONS open data. Eight models (naive baselines, SARIMA, SARIMAX, LightGBM, Chronos-Bolt, Chronos-2 and an average of four of them) are compared in an 11-year backtest against the official 2027 projection of 88,785 average MW by ONS, EPE and CCEE.

[Report in English](https://lucasnvieira.github.io/previsao-carga-ons/en/)

**Findings**

- **The official projection is a good central estimate.** The average of 4 models forecasts 88,567 average MW for 2027, 3.8% above 2026. The chance that load exceeds the official projection is **45%**, practically a coin toss.
- **To cover 9 in 10 scenarios, plan for up to 90,991 average MW**, 2.5% above the target. The low scenario (1 in 10) is 86,209.
- **The two newest months change the answer.** With consolidated data only up to September 2026 the chance was 10%. October and November came in 6.6% and 9.3% above 2025 in the hourly curve and moved it to 45%.
- **The series has a break.** Since 29 April 2023 ONS adds distributed generation (MMGD, such as rooftop solar) to the load. I estimated the step at 5.3% and adjusted the history; one standard error either way gives 40% to 53%, and the 3.9% of the first version, whose fit stopped before converging, gives 48%.
- **TIAGO reads the same files but gets aggregations wrong.** In five questions to the ONS AI assistant, values read straight from the files matched, but sums across subsystems were wrong in three of four cases (for example 21,005 instead of 84,021 for September 2026).
- **Good simple models beat complex ones.** SARIMA airline had the lowest next-year error (2.12%), close to the 4-model average (2.13%), Chronos-2 and SARIMAX. LightGBM missed by 2.89% and the naive baselines by 3.46% to 4.32%.
- **Checking an agent.** Section 08 of the report has a recorded conversation: six questions to another agent, on three datasets, each answer with its queries and a check. Section 09 shows a local [Grafana prototype](grafana) that follows the hourly load, with three alerts.

**Stack:** Python, pandas, statsmodels, LightGBM, Chronos (Amazon), GitHub Actions, HTML/SVG. **Data:** [ONS open data](https://dados.ons.org.br), CC-BY, downloaded at run time and not stored in the repository (a run repeats the cut of the published one, files of 18 December 2026, unless `ONS_CUTOFF=latest`); changes made: subsystems summed, hourly curve averaged by month, April 2023 break adjusted. No affiliation with ONS, EPE or CCEE.

**AI use:** I used Claude Code (Anthropic) as a tool in this project, to write the code and review the text. I set the topic and the question, guided the work and reviewed the results.
