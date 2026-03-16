# DevOps Metrics Platform: DORA, SPACE & DevEx

> Работающая платформа для сбора, хранения и визуализации метрик эффективности разработки.  
> Научная работа — РЭУ им. Плеханова, ВШКМиС, ПИ06-22б, Коптяев Л.Э.

## Как это работает

```
┌──────────┐     ┌──────────────────┐     ┌────────────┐     ┌─────────┐
│ Git /    │────▶│ Metrics Collector │────▶│ Prometheus │────▶│ Grafana │
│ CI/CD    │     │  :8080/metrics   │     │   :9090    │     │  :3000  │
└──────────┘     └──────────────────┘     └────────────┘     └─────────┘
                   Python + HTTP            Scrape 15s        Dashboard
                   DORA / SPACE / DevEx     Хранение          Визуализация
                                            Алерты            Auto-provision
```

**Collector** собирает и вычисляет метрики → экспортирует в формате Prometheus.  
**Prometheus** скрейпит их каждые 15 секунд, хранит временные ряды, обрабатывает алерты.  
**Grafana** подключена к Prometheus автоматически, dashboard загружается при старте.

## Быстрый старт

```bash
git clone https://github.com/ProksiR/devops-dora-space-devex-report.git
cd devops-dora-space-devex-report

# Поднять весь стек одной командой
make up
```

После запуска:

| Сервис | URL | Описание |
|--------|-----|----------|
| **Collector** | http://localhost:8080/metrics | Метрики в формате Prometheus |
| **Prometheus** | http://localhost:9090 | Хранение и запросы метрик |
| **Grafana** | http://localhost:3000 | Dashboard (admin / admin) |

Dashboard загружается автоматически — Grafana при старте подключает Prometheus как datasource и импортирует JSON-файл дашборда без ручной настройки.

## Что внутри

### Метрики (Collector → /metrics)

```
# DORA
dora_deployment_frequency    15.0     # деплоев в неделю
dora_lead_time_minutes       80.0     # минут от коммита до деплоя
dora_change_failure_rate     10.0     # % неудачных деплоев
dora_mttr_minutes            30.0     # минут на восстановление

# SPACE
space_satisfaction_score     3.8      # удовлетворённость (1-5)
space_ci_success_rate        95.0     # % успешных сборок
space_commits_total          120      # коммитов за период
space_pipeline_duration_minutes 8.0   # минут на CI-pipeline

# DevEx
devex_feedback_loops         3.5      # скорость обратной связи (1-5)
devex_cognitive_load         3.2      # когнитивная нагрузка (1-5)
devex_flow_state             3.3      # состояние потока (1-5)
```

### CI/CD Pipeline (GitHub Actions)

```
Push → Lint → Test → Build Docker → Deploy → Record DORA Event
```

Файл `ci_cd/github_actions.yml` — полный pipeline с 5 jobs.  
Последний job отправляет событие деплоя в Collector для расчёта DORA-метрик.

### Prometheus Alerts

6 правил алертинга в `monitoring/prometheus/alerts.yml`:
- Lead Time > 2 часов
- CFR > 15%
- MTTR > 1 час
- CI pipeline > 15 мин
- DevEx Flow State < 3.0
- Collector не обновляет данные > 5 мин

## Команды

```bash
make up         # Поднять стек (Collector + Prometheus + Grafana)
make down       # Остановить
make status     # Проверить что всё работает
make logs       # Логи контейнеров
make test       # 18 unit-тестов
make demo       # Демонстрация метрик в терминале
make clean      # Удалить всё
```

## Структура

```
.
├── run_demo.py                 # Демо всех метрик в терминале
├── docker/
│   ├── Dockerfile              # Образ Collector
│   └── docker-compose.yml      # Весь стек: Collector + Prometheus + Grafana
├── scripts/                    # Python-модули расчёта метрик
│   ├── dora_metrics.py         # DORA: 4 метрики + классификация
│   ├── lead_time.py            # Lead Time for Changes
│   ├── deploy_frequency.py     # Deployment Frequency
│   ├── change_failure_rate.py  # Change Failure Rate
│   ├── mttr.py                 # Mean Time to Recovery
│   ├── space_metrics.py        # SPACE: S/P/A/C/E
│   ├── devex_survey.py         # DevEx: feedback, cognitive load, flow
│   ├── git_activity.py         # Git-активность
│   └── metrics_collector.py    # HTTP /metrics exporter
├── ci_cd/
│   └── github_actions.yml      # CI/CD pipeline
├── monitoring/
│   ├── prometheus/
│   │   ├── prometheus.yml      # Конфигурация scraping
│   │   └── alerts.yml          # 6 правил алертинга
│   └── grafana/
│       ├── dashboards/
│       │   └── dora_dashboard.json  # Dashboard: DORA + SPACE + DevEx
│       └── provisioning/            # Автоконфигурация Grafana
│           ├── datasources/prometheus.yml
│           └── dashboards/dashboards.yml
├── examples/                   # Тестовые данные
├── tests/                      # 18 unit-тестов
├── Makefile                    # Все команды
└── requirements.txt
```

## Технологии

Python 3.11+ · Docker · Docker Compose · Prometheus · Grafana · GitHub Actions
