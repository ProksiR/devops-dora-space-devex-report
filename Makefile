.PHONY: help up down status logs test demo clean

help:  ## Показать справку
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

# ─── Docker Stack ─────────────────────────────

up:  ## 🚀 Поднять весь стек (Collector + Prometheus + Grafana)
	@echo ""
	@echo "  Собираю и запускаю контейнеры..."
	@echo ""
	docker-compose -f docker/docker-compose.yml up -d --build
	@echo ""
	@echo "  ╔══════════════════════════════════════════════════╗"
	@echo "  ║  ✅ Стек запущен!                                ║"
	@echo "  ║                                                  ║"
	@echo "  ║  Collector:  http://localhost:8080/metrics        ║"
	@echo "  ║  Prometheus: http://localhost:9090                ║"
	@echo "  ║  Grafana:    http://localhost:3000  (admin/admin) ║"
	@echo "  ║                                                  ║"
	@echo "  ║  Dashboard загружается автоматически.             ║"
	@echo "  ║  Данные появятся через ~30 секунд.               ║"
	@echo "  ╚══════════════════════════════════════════════════╝"
	@echo ""

down:  ## Остановить стек
	docker-compose -f docker/docker-compose.yml down
	@echo "  Стек остановлен."

status:  ## Статус контейнеров
	@docker-compose -f docker/docker-compose.yml ps
	@echo ""
	@echo "  Проверка endpoints:"
	@curl -sf http://localhost:8080/health > /dev/null 2>&1 && echo "  ✅ Collector:  http://localhost:8080/metrics" || echo "  ❌ Collector:  не отвечает"
	@curl -sf http://localhost:9090/-/healthy > /dev/null 2>&1 && echo "  ✅ Prometheus: http://localhost:9090" || echo "  ❌ Prometheus: не отвечает"
	@curl -sf http://localhost:3000/api/health > /dev/null 2>&1 && echo "  ✅ Grafana:    http://localhost:3000" || echo "  ❌ Grafana:    не отвечает"

logs:  ## Логи всех контейнеров
	docker-compose -f docker/docker-compose.yml logs -f --tail=50

# ─── Тесты и демо ─────────────────────────────

test:  ## Запустить unit-тесты (18 тестов)
	pip install -r requirements.txt -q 2>/dev/null; pytest tests/ -v --tb=short

demo:  ## Запустить демонстрацию метрик в терминале
	python run_demo.py

# ─── Отдельные скрипты ─────────────────────────

lead-time:  ## Анализ Lead Time
	python scripts/lead_time.py --csv examples/dora_metrics.csv

deploy-freq:  ## Анализ Deployment Frequency
	python scripts/deploy_frequency.py

cfr:  ## Анализ Change Failure Rate
	python scripts/change_failure_rate.py

mttr:  ## Анализ MTTR
	python scripts/mttr.py

devex:  ## Анализ Developer Experience
	python scripts/devex_survey.py --input examples/devex_responses.json

# ─── Очистка ───────────────────────────────────

clean:  ## Удалить контейнеры, volumes и кэш
	docker-compose -f docker/docker-compose.yml down -v 2>/dev/null || true
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
