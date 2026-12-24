# Monitoramento da carga no Grafana (protótipo local)

Painel e alertas sobre a carga horária do SIN, lidos das mesmas tabelas gold do relatório. Roda só na máquina de quem abre: não há link público, e nenhum alerta manda mensagem.

![Painel: pico em 24 horas, comparação com 2025, projeção do mês, carga hora a hora, alertas e coletas](../app/img/painel-claro.webp)

| O que responde | Painel |
|---|---|
| A carga passou do pico de 2025? | Pico em 24 h, carga hora a hora com o limite, horas por dia acima do limite, alertas |
| Quanto cresceu contra o mesmo período de 2025? | Contra 2025 (mesmos dias e horas), carga hora a hora com o mesmo dia da semana, 52 semanas antes |
| O mês vai passar da projeção oficial? | Contra a projeção, carga mensal com a estimativa |
| Dá para confiar no dado de hoje? | Último dado, alertas de atraso e de horas faltando, coletas com horas novas e revisadas |

O ONS publica a curva horária cerca de dois dias depois, então o painel acompanha o dado publicado, não o tempo real. A média da curva horária tem um nível diferente do da carga mensal; por isso a projeção só é comparada com a carga mensal ou com a estimativa do relatório.

## Como rodar

```bash
python src/download.py --first-hourly-year 2000
(cd dbt && dbt build --profiles-dir . --vars '{load_until: "2026-12-01", hourly_until: "2026-12-01"}')
cp grafana/.env.example grafana/.env        # escolha as duas senhas
docker compose -f grafana/docker-compose.yml up -d
set -a; . grafana/.env; set +a
pip install "psycopg[binary]"
python grafana/load.py data/warehouse.duckdb
```

Painel em http://localhost:3000. As duas `--vars` abrem o corte do relatório publicado, que termina em novembro.

## Arquivos

- `views.sql`: todas as regras (limite, comparações, estimativa, alertas), uma vez só. Painéis e alertas só leem.
- `load.py`: leva as tabelas gold para o PostgreSQL numa transação e registra horas novas e horas revisadas.
- `dashboards/` e `provisioning/`: painel (`carga-sin.json` em português, `sin-load.json` em inglês), fonte e três alertas em arquivo, sem clique na tela.

O Grafana entra no banco com um usuário que só lê o esquema `monitor`. Dados: ONS, licença CC-BY.
