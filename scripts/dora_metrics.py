"""
dora_metrics.py — Основной модуль расчёта DORA-метрик.

Собирает данные из Git API и CI/CD системы,
вычисляет 4 ключевые метрики DORA:
  - Deployment Frequency
  - Lead Time for Changes
  - Change Failure Rate
  - Mean Time to Recovery

Использование:
    from scripts.dora_metrics import DORAMetrics

    dora = DORAMetrics(github_token="...", repo="org/repo")
    report = dora.calculate_all(period_days=30)
    print(report)
"""

import os
import json
import logging
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import Optional

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"

# Классификация команд по DORA (Accelerate, 2018)
DORA_CLASSIFICATION = {
    "elite": {
        "deploy_frequency": "Multiple times per day",
        "lead_time": "< 1 hour",
        "change_failure_rate": "< 5%",
        "mttr": "< 1 hour",
    },
    "high": {
        "deploy_frequency": "Daily to weekly",
        "lead_time": "< 1 day",
        "change_failure_rate": "< 10%",
        "mttr": "< 1 day",
    },
    "medium": {
        "deploy_frequency": "Weekly to monthly",
        "lead_time": "1 day to 1 week",
        "change_failure_rate": "< 15%",
        "mttr": "< 1 week",
    },
    "low": {
        "deploy_frequency": "Monthly or less",
        "lead_time": "> 1 month",
        "change_failure_rate": "> 15%",
        "mttr": "> 1 month",
    },
}


@dataclass
class DORAReport:
    """Отчёт по DORA-метрикам за период."""
    period_start: str
    period_end: str
    deployment_frequency: float          # деплоев в неделю
    lead_time_minutes: float             # среднее время в минутах
    change_failure_rate: float           # процент (0-100)
    mttr_minutes: float                  # среднее время восстановления
    total_deployments: int
    failed_deployments: int
    total_incidents: int
    classification: str                  # elite / high / medium / low

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)


class DORAMetrics:
    """
    Класс для расчёта DORA-метрик из GitHub API.

    Параметры:
        github_token: GitHub Personal Access Token
        repo: полное имя репозитория (owner/repo)
        production_branch: ветка production (default: main)
    """

    def __init__(
        self,
        github_token: Optional[str] = None,
        repo: Optional[str] = None,
        production_branch: str = "main",
    ):
        self.token = github_token or os.getenv("GITHUB_TOKEN", "")
        self.repo = repo or os.getenv("GITHUB_REPO", "")
        self.branch = production_branch
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github.v3+json",
        }

    # ──────────────────────────────────────────────
    # GitHub API helpers
    # ──────────────────────────────────────────────

    def _get(self, endpoint: str, params: dict = None) -> list | dict:
        """GET-запрос к GitHub API с пагинацией."""
        url = f"{GITHUB_API}/repos/{self.repo}/{endpoint}"
        all_items = []
        page = 1

        while True:
            p = {**(params or {}), "per_page": 100, "page": page}
            resp = requests.get(url, headers=self.headers, params=p, timeout=30)
            resp.raise_for_status()
            data = resp.json()

            if isinstance(data, list):
                if not data:
                    break
                all_items.extend(data)
                page += 1
            else:
                return data

        return all_items

    def _get_deployments(self, since: datetime) -> list[dict]:
        """Получить список деплоев в production."""
        deployments = self._get("deployments", {"environment": "production"})
        return [
            d for d in deployments
            if datetime.fromisoformat(d["created_at"].replace("Z", "+00:00")).replace(tzinfo=None) >= since
        ]

    def _get_workflow_runs(self, since: datetime) -> list[dict]:
        """Получить CI/CD runs (GitHub Actions) как прокси для деплоев."""
        runs = self._get("actions/runs", {"branch": self.branch, "status": "completed"})
        return [
            r for r in runs
            if datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).replace(tzinfo=None) >= since
        ]

    def _get_commits(self, since: datetime) -> list[dict]:
        """Получить коммиты в production-ветку."""
        return self._get("commits", {
            "sha": self.branch,
            "since": since.isoformat() + "Z",
        })

    def _get_issues(self, since: datetime, label: str = "incident") -> list[dict]:
        """Получить инциденты (issues с меткой incident)."""
        issues = self._get("issues", {
            "labels": label,
            "state": "closed",
            "since": since.isoformat() + "Z",
        })
        return issues

    # ──────────────────────────────────────────────
    # Метрика 1: Deployment Frequency
    # ──────────────────────────────────────────────

    def calc_deployment_frequency(self, deployments: list, period_days: int) -> float:
        """
        Deployment Frequency = количество деплоев / количество недель.

        Returns:
            float — среднее количество деплоев в неделю
        """
        weeks = max(period_days / 7, 1)
        frequency = len(deployments) / weeks
        logger.info(f"Deployment Frequency: {frequency:.2f} deploys/week ({len(deployments)} deploys / {weeks:.1f} weeks)")
        return round(frequency, 2)

    # ──────────────────────────────────────────────
    # Метрика 2: Lead Time for Changes
    # ──────────────────────────────────────────────

    def calc_lead_time(self, commits: list, deployments: list) -> float:
        """
        Lead Time = среднее(время деплоя - время коммита).

        Для каждого деплоя находит соответствующий коммит и считает разницу.

        Returns:
            float — среднее Lead Time в минутах
        """
        if not deployments or not commits:
            logger.warning("Нет данных для расчёта Lead Time")
            return 0.0

        lead_times = []

        for deploy in deployments:
            deploy_time = datetime.fromisoformat(
                deploy["created_at"].replace("Z", "+00:00")
            ).replace(tzinfo=None)

            # SHA коммита, связанного с деплоем
            deploy_sha = deploy.get("sha", "")

            # Ищем коммит по SHA
            for commit in commits:
                if commit["sha"] == deploy_sha:
                    commit_time = datetime.fromisoformat(
                        commit["commit"]["author"]["date"].replace("Z", "+00:00")
                    ).replace(tzinfo=None)

                    delta = (deploy_time - commit_time).total_seconds() / 60
                    if delta > 0:
                        lead_times.append(delta)
                    break

        if not lead_times:
            logger.warning("Не удалось связать деплои с коммитами")
            return 0.0

        avg = sum(lead_times) / len(lead_times)
        logger.info(f"Lead Time: {avg:.1f} min (avg over {len(lead_times)} deployments)")
        return round(avg, 1)

    # ──────────────────────────────────────────────
    # Метрика 3: Change Failure Rate
    # ──────────────────────────────────────────────

    def calc_change_failure_rate(self, deployments: list, failed: list) -> float:
        """
        Change Failure Rate = (неудачные деплои / всего деплоев) × 100%.

        Returns:
            float — CFR в процентах
        """
        total = len(deployments)
        if total == 0:
            return 0.0

        rate = (len(failed) / total) * 100
        logger.info(f"Change Failure Rate: {rate:.1f}% ({len(failed)}/{total})")
        return round(rate, 1)

    # ──────────────────────────────────────────────
    # Метрика 4: Mean Time to Recovery
    # ──────────────────────────────────────────────

    def calc_mttr(self, incidents: list) -> float:
        """
        MTTR = среднее время от открытия до закрытия инцидента.

        Returns:
            float — MTTR в минутах
        """
        if not incidents:
            logger.warning("Нет инцидентов для расчёта MTTR")
            return 0.0

        recovery_times = []

        for issue in incidents:
            created = datetime.fromisoformat(
                issue["created_at"].replace("Z", "+00:00")
            ).replace(tzinfo=None)

            closed = issue.get("closed_at")
            if closed:
                closed_dt = datetime.fromisoformat(
                    closed.replace("Z", "+00:00")
                ).replace(tzinfo=None)
                delta = (closed_dt - created).total_seconds() / 60
                recovery_times.append(delta)

        if not recovery_times:
            return 0.0

        avg = sum(recovery_times) / len(recovery_times)
        logger.info(f"MTTR: {avg:.1f} min (avg over {len(recovery_times)} incidents)")
        return round(avg, 1)

    # ──────────────────────────────────────────────
    # Классификация команды
    # ──────────────────────────────────────────────

    def classify_team(self, freq: float, lt: float, cfr: float, mttr: float) -> str:
        """
        Определяет уровень команды по классификации DORA.

        Returns:
            str — elite / high / medium / low
        """
        # Deploy Frequency: deploys/week
        # Lead Time: minutes
        # CFR: percentage
        # MTTR: minutes

        score = 0

        # Deployment Frequency scoring
        if freq >= 7:       # daily or more
            score += 4
        elif freq >= 1:     # weekly
            score += 3
        elif freq >= 0.25:  # monthly
            score += 2
        else:
            score += 1

        # Lead Time scoring
        if lt <= 60:        # < 1 hour
            score += 4
        elif lt <= 1440:    # < 1 day
            score += 3
        elif lt <= 10080:   # < 1 week
            score += 2
        else:
            score += 1

        # CFR scoring
        if cfr < 5:
            score += 4
        elif cfr < 10:
            score += 3
        elif cfr < 15:
            score += 2
        else:
            score += 1

        # MTTR scoring
        if mttr <= 60:      # < 1 hour
            score += 4
        elif mttr <= 1440:  # < 1 day
            score += 3
        elif mttr <= 10080: # < 1 week
            score += 2
        else:
            score += 1

        avg_score = score / 4

        if avg_score >= 3.5:
            return "elite"
        elif avg_score >= 2.5:
            return "high"
        elif avg_score >= 1.5:
            return "medium"
        else:
            return "low"

    # ──────────────────────────────────────────────
    # Основной метод: расчёт всех метрик
    # ──────────────────────────────────────────────

    def calculate_all(self, period_days: int = 30) -> DORAReport:
        """
        Рассчитать все 4 DORA-метрики за указанный период.

        Args:
            period_days: количество дней для анализа (default: 30)

        Returns:
            DORAReport — полный отчёт
        """
        since = datetime.utcnow() - timedelta(days=period_days)
        now = datetime.utcnow()

        logger.info(f"Сбор данных за период: {since.date()} — {now.date()}")

        # Сбор данных
        deployments = self._get_deployments(since)
        commits = self._get_commits(since)
        incidents = self._get_issues(since, label="incident")

        # Фильтрация неудачных деплоев (статус failure/error)
        failed = [d for d in deployments if d.get("status") in ("failure", "error")]

        # Расчёт метрик
        freq = self.calc_deployment_frequency(deployments, period_days)
        lt = self.calc_lead_time(commits, deployments)
        cfr = self.calc_change_failure_rate(deployments, failed)
        mttr = self.calc_mttr(incidents)

        # Классификация
        classification = self.classify_team(freq, lt, cfr, mttr)
        logger.info(f"Классификация команды: {classification.upper()}")

        return DORAReport(
            period_start=since.strftime("%Y-%m-%d"),
            period_end=now.strftime("%Y-%m-%d"),
            deployment_frequency=freq,
            lead_time_minutes=lt,
            change_failure_rate=cfr,
            mttr_minutes=mttr,
            total_deployments=len(deployments),
            failed_deployments=len(failed),
            total_incidents=len(incidents),
            classification=classification,
        )


# ──────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Расчёт DORA-метрик")
    parser.add_argument("--repo", required=True, help="GitHub repo (owner/repo)")
    parser.add_argument("--days", type=int, default=30, help="Период анализа (дни)")
    parser.add_argument("--output", default=None, help="Файл для сохранения отчёта (JSON)")
    args = parser.parse_args()

    dora = DORAMetrics(repo=args.repo)
    report = dora.calculate_all(period_days=args.days)

    print("\n" + "=" * 60)
    print("  DORA METRICS REPORT")
    print("=" * 60)
    print(f"  Период:               {report.period_start} — {report.period_end}")
    print(f"  Deployment Frequency:  {report.deployment_frequency} deploys/week")
    print(f"  Lead Time:             {report.lead_time_minutes} min")
    print(f"  Change Failure Rate:   {report.change_failure_rate}%")
    print(f"  MTTR:                  {report.mttr_minutes} min")
    print(f"  Всего деплоев:         {report.total_deployments}")
    print(f"  Неудачных:             {report.failed_deployments}")
    print(f"  Инцидентов:            {report.total_incidents}")
    print(f"  Классификация:         {report.classification.upper()}")
    print("=" * 60)

    if args.output:
        with open(args.output, "w") as f:
            f.write(report.to_json())
        print(f"\nОтчёт сохранён: {args.output}")
