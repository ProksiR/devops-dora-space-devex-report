# Руководство по метрикам DevOps

## DORA Metrics

| Метрика | Формула | Источник данных | Цель (Elite) |
|---------|---------|-----------------|--------------|
| Deployment Frequency | deploys / week | GitHub Actions API | > 1/день |
| Lead Time | T(deploy) - T(commit) | Git + CI/CD API | < 1 час |
| Change Failure Rate | failed / total × 100% | CI/CD + Incidents | < 5% |
| MTTR | Σ recovery_time / N | Incident tracker | < 1 час |

## SPACE Dimensions

- **S (Satisfaction)**: Опросы разработчиков (ежемесячно)
- **P (Performance)**: CI success rate, release quality
- **A (Activity)**: Commits, PRs, tasks (автоматический сбор)
- **C (Communication)**: PR review time, collaboration metrics
- **E (Efficiency)**: Pipeline duration, flow state indicators

## DevEx Components

- **Feedback Loops**: CI time, review time, staging deploy time
- **Cognitive Load**: Architecture complexity, tooling overhead
- **Flow State**: Interruptions, context switching, meeting load

## Архитектура сбора

```
Git Webhooks ──┐
CI/CD API ─────┤──▶ Metrics Collector ──▶ Prometheus ──▶ Grafana
Jira API ──────┤
Survey Data ───┘
```

## Запуск

```bash
# Локально
docker-compose -f docker/docker-compose.yml up -d

# Kubernetes
kubectl apply -f k8s/
```
