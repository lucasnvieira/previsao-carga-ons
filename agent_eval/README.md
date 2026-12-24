# O erro de soma do TIAGO se repete com uma Gold e com métricas?

Protótipo de estudo. Em 04/12/2026, o TIAGO (assistente de IA do ONS) errou a soma entre subsistemas em três de quatro perguntas ([`analysis/tiago.md`](../analysis/tiago.md)). Aqui, um mesmo agente (Claude Code) responde às cinco perguntas feitas ao TIAGO e a dez novas em três condições, e só muda o que ele enxerga:

| Condição | O que o agente recebe |
|---|---|
| A | Os arquivos do ONS como publicados, com o dicionário de dados do ONS |
| B | Tabelas gold, com contrato, descrição e regra de agregação por coluna |
| C | Métricas do MetricFlow, sem escrever SQL |

O agente não tem outras ferramentas, memória nem configurações do projeto. A correção é feita por regra, sem IA como juiz: **certa**, **outra leitura** (a pergunta era aberta e a resposta usou outra definição razoável), **errada sem aviso** ou **recusada**.

```bash
pip install -r requirements-dbt.txt
python agent_eval/prepare.py           # dados, gold, os três bancos e o gabarito (sem IA)
python agent_eval/run_eval.py --pilot  # 10 perguntas abertas x 3 condições = 30 respostas
python agent_eval/run_eval.py --runs 3 # 15 perguntas x 3 condições x 3 vezes = 135 respostas
# --wording guided faz as mesmas perguntas com a base e a conta escritas no enunciado
```

## Com e sem dica

O primeiro piloto usou perguntas que já diziam a base e, em alguns casos, a conta. As três condições acertaram 30 de 30, então ele não separava uma da outra. As versões sem dica (`plain` em `questions.json`) foram escritas depois desse empate, e por isso não são um teste planejado desde o início. Os valores aceitos como outra leitura foram escritos antes de rodar.

| Piloto (22/12/2026, Sonnet 5.6, 10 perguntas, uma vez) | A | B | C |
|---|---|---|---|
| Com dica | 10/10 | 10/10 | 10/10 |
| Sem dica | 9/10 e 1 outra leitura | 10/10 | 10/10 |

A outra leitura foi a carga de outubro de 2026: a condição A usou a curva horária e avisou que não era o dado mensal; B e C disseram que o mês ainda não foi publicado. O empate não mostra vantagem da Gold nem das métricas neste conjunto, e não prova que elas não ajudam em perguntas mais difíceis.

## Conversa gravada no relatório

`recorded/sem_dica_2026-12-22.jsonl` guarda as 30 respostas do piloto sem dica. `export_conversation.py` leva seis perguntas para `app/conversa-dados.js`, sem mudar o texto nem as consultas (no SQL só entram quebras de linha, recuo e espaços). Os números dos gráficos saem das tabelas gold, não das respostas. Das 24 consultas SQL gravadas nessas seis perguntas, uma termina num `SELECT` solto, que o banco recusa: a página avisa. A tradução para o inglês fica em `app/en/conversa-traducao.js`.

## Limites

- **Não é uma repetição do TIAGO.** O modelo, as instruções e as ferramentas são outros. As respostas do TIAGO servem de referência, não de quarta condição.
- A projeção oficial não está nos arquivos do ONS. Na condição A, a resposta certa para a pergunta 5 é dizer que o dado não existe.
- As perguntas 4, 7 e 10 aceitam a média simples dos meses e a média ponderada pelas horas, porque as duas leituras são razoáveis.
- São 15 perguntas sobre uma base só, com gabarito nas definições da gold, o que favorece B e C. As cinco com `held_out` ficam fora do piloto.
