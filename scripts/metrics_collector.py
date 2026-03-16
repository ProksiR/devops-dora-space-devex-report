"""
metrics_collector.py — Агрегатор метрик DORA/SPACE/DevEx для Prometheus.

Запускает HTTP-сервер с эндпоинтом /metrics в формате Prometheus.
Периодически собирает данные из Git API и CI/CD.

Использование:
    python scripts/metrics_collector.py --port 8080 --interval 300
    # → http://localhost:8080/metrics
"""

import os
import time
import json
import logging
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# Текущие значения метрик (потокобезопасный доступ через lock)
_metrics_lock = threading.Lock()
_current_metrics: dict = {}


class MetricsHandler(BaseHTTPRequestHandler):
    """HTTP handler для /metrics endpoint (Prometheus формат)."""

    def do_GET(self):
        if self.path == "/metrics":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(self._format_prometheus().encode())
        elif self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok"}).encode())
        else:
            self.send_response(404)
            self.end_headers()

    def _format_prometheus(self) -> str:
        """Форматировать метрики в Prometheus exposition format."""
        with _metrics_lock:
            m = _current_metrics.copy()

        lines = []

        # DORA метрики
        lines.append("# HELP dora_deployment_frequency Deployments per week")
        lines.append("# TYPE dora_deployment_frequency gauge")
        lines.append(f'dora_deployment_frequency {m.get("deployment_frequency", 0)}')

        lines.append("# HELP dora_lead_time_minutes Lead time for changes in minutes")
        lines.append("# TYPE dora_lead_time_minutes gauge")
        lines.append(f'dora_lead_time_minutes {m.get("lead_time_minutes", 0)}')

        lines.append("# HELP dora_change_failure_rate Change failure rate percentage")
        lines.append("# TYPE dora_change_failure_rate gauge")
        lines.append(f'dora_change_failure_rate {m.get("change_failure_rate", 0)}')

        lines.append("# HELP dora_mttr_minutes Mean time to recovery in minutes")
        lines.append("# TYPE dora_mttr_minutes gauge")
        lines.append(f'dora_mttr_minutes {m.get("mttr_minutes", 0)}')

        # SPACE метрики
        lines.append("# HELP space_satisfaction_score Developer satisfaction (1-5)")
        lines.append("# TYPE space_satisfaction_score gauge")
        lines.append(f'space_satisfaction_score {m.get("satisfaction_score", 0)}')

        lines.append("# HELP space_ci_success_rate CI/CD success rate percentage")
        lines.append("# TYPE space_ci_success_rate gauge")
        lines.append(f'space_ci_success_rate {m.get("ci_success_rate", 0)}')

        lines.append("# HELP space_commits_total Total commits in period")
        lines.append("# TYPE space_commits_total gauge")
        lines.append(f'space_commits_total {m.get("total_commits", 0)}')

        lines.append("# HELP space_pr_review_time_hours Average PR review time")
        lines.append("# TYPE space_pr_review_time_hours gauge")
        lines.append(f'space_pr_review_time_hours {m.get("avg_review_hours", 0)}')

        lines.append("# HELP space_pipeline_duration_minutes Average pipeline duration")
        lines.append("# TYPE space_pipeline_duration_minutes gauge")
        lines.append(f'space_pipeline_duration_minutes {m.get("avg_pipeline_minutes", 0)}')

        # DevEx метрики
        lines.append("# HELP devex_feedback_loops Feedback loops score (1-5)")
        lines.append("# TYPE devex_feedback_loops gauge")
        lines.append(f'devex_feedback_loops {m.get("devex_feedback", 0)}')

        lines.append("# HELP devex_cognitive_load Cognitive load score (1-5)")
        lines.append("# TYPE devex_cognitive_load gauge")
        lines.append(f'devex_cognitive_load {m.get("devex_cognitive", 0)}')

        lines.append("# HELP devex_flow_state Flow state score (1-5)")
        lines.append("# TYPE devex_flow_state gauge")
        lines.append(f'devex_flow_state {m.get("devex_flow", 0)}')

        # Мета
        lines.append("# HELP metrics_last_updated Unix timestamp of last update")
        lines.append("# TYPE metrics_last_updated gauge")
        lines.append(f'metrics_last_updated {m.get("last_updated", 0)}')

        return "\n".join(lines) + "\n"

    def log_message(self, format, *args):
        pass  # тихий режим


def collect_metrics_loop(interval: int = 300):
    """Цикл сбора метрик с заданным интервалом (сек)."""
    global _current_metrics

    while True:
        try:
            logger.info("Сбор метрик...")
            # В production здесь вызываются DORAMetrics, SPACEMetrics, DevExAnalyzer
            # Для демо — статические значения
            new_metrics = {
                "deployment_frequency": 15.0,
                "lead_time_minutes": 80.0,
                "change_failure_rate": 10.0,
                "mttr_minutes": 30.0,
                "satisfaction_score": 3.8,
                "ci_success_rate": 95.0,
                "total_commits": 120,
                "avg_review_hours": 2.1,
                "avg_pipeline_minutes": 8.0,
                "devex_feedback": 3.5,
                "devex_cognitive": 3.2,
                "devex_flow": 3.3,
                "last_updated": int(time.time()),
            }

            with _metrics_lock:
                _current_metrics = new_metrics

            logger.info(f"Метрики обновлены: {len(new_metrics)} показателей")
        except Exception as e:
            logger.error(f"Ошибка сбора метрик: {e}")

        time.sleep(interval)


def main(port: int = 8080, interval: int = 300):
    # Запуск сбора в фоне
    collector = threading.Thread(target=collect_metrics_loop, args=(interval,), daemon=True)
    collector.start()

    # HTTP-сервер
    server = HTTPServer(("0.0.0.0", port), MetricsHandler)
    logger.info(f"Metrics server: http://0.0.0.0:{port}/metrics")
    server.serve_forever()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="DevOps Metrics Collector")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--interval", type=int, default=300, help="Интервал сбора (сек)")
    args = parser.parse_args()
    main(port=args.port, interval=args.interval)
