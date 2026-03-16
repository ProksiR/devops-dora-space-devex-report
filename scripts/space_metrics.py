"""
space_metrics.py — Сбор и расчёт метрик модели SPACE.

S — Satisfaction and Well-being
P — Performance
A — Activity
C — Communication and Collaboration
E — Efficiency and Flow

Источники данных:
  - Git API (activity, communication)
  - CI/CD API (performance, efficiency)
  - Опросы (satisfaction)

Использование:
    python scripts/space_metrics.py --repo owner/repo --days 30
"""

import json
import statistics
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from typing import Optional

import requests
import os


@dataclass
class SPACEReport:
    period: str
    satisfaction: dict = field(default_factory=dict)
    performance: dict = field(default_factory=dict)
    activity: dict = field(default_factory=dict)
    communication: dict = field(default_factory=dict)
    efficiency: dict = field(default_factory=dict)


class SPACEMetrics:
    """Сбор метрик SPACE из Git и CI/CD."""

    def __init__(self, github_token: str = None, repo: str = None):
        self.token = github_token or os.getenv("GITHUB_TOKEN", "")
        self.repo = repo or os.getenv("GITHUB_REPO", "")
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github.v3+json",
        }

    def _get(self, endpoint: str, params: dict = None) -> list:
        url = f"https://api.github.com/repos/{self.repo}/{endpoint}"
        resp = requests.get(url, headers=self.headers, params={**(params or {}), "per_page": 100}, timeout=30)
        resp.raise_for_status()
        return resp.json()

    # ── S: Satisfaction ──
    def collect_satisfaction(self, survey_file: str = None) -> dict:
        """
        Собрать метрики удовлетворённости из файла опроса.
        Формат: JSON с полями score (1-5), comments.
        """
        if survey_file:
            with open(survey_file) as f:
                data = json.load(f)
            scores = [r["overall_satisfaction"] for r in data.get("responses", [])]
            return {
                "avg_score": round(statistics.mean(scores), 2) if scores else 0,
                "responses_count": len(scores),
                "nps": self._calc_nps(scores),
            }
        return {"avg_score": 0, "responses_count": 0, "nps": 0}

    @staticmethod
    def _calc_nps(scores: list[int]) -> float:
        """Net Promoter Score (адаптированный для шкалы 1-5)."""
        if not scores:
            return 0.0
        promoters = sum(1 for s in scores if s >= 4) / len(scores) * 100
        detractors = sum(1 for s in scores if s <= 2) / len(scores) * 100
        return round(promoters - detractors, 1)

    # ── P: Performance ──
    def collect_performance(self, since: datetime) -> dict:
        """Метрики результатов: успешные релизы, стабильность."""
        runs = self._get("actions/runs", {"branch": "main", "status": "completed"})
        recent = [r for r in runs if datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).replace(tzinfo=None) >= since]
        success = [r for r in recent if r["conclusion"] == "success"]
        return {
            "total_runs": len(recent),
            "successful_runs": len(success),
            "success_rate": round(len(success) / max(len(recent), 1) * 100, 1),
        }

    # ── A: Activity ──
    def collect_activity(self, since: datetime) -> dict:
        """Метрики активности: коммиты, PR, ревью."""
        commits = self._get("commits", {"sha": "main", "since": since.isoformat() + "Z"})
        pulls = self._get("pulls", {"state": "all", "sort": "updated", "direction": "desc"})
        recent_pulls = [p for p in pulls if datetime.fromisoformat(p["updated_at"].replace("Z", "+00:00")).replace(tzinfo=None) >= since]

        # Активность по разработчикам
        authors = {}
        for c in commits:
            author = c.get("author", {}).get("login", "unknown") if c.get("author") else "unknown"
            authors[author] = authors.get(author, 0) + 1

        return {
            "total_commits": len(commits),
            "total_pull_requests": len(recent_pulls),
            "unique_contributors": len(authors),
            "commits_per_contributor": round(len(commits) / max(len(authors), 1), 1),
            "top_contributors": dict(sorted(authors.items(), key=lambda x: -x[1])[:5]),
        }

    # ── C: Communication ──
    def collect_communication(self, since: datetime) -> dict:
        """Метрики коммуникации: время ревью, комментарии."""
        pulls = self._get("pulls", {"state": "closed", "sort": "updated", "direction": "desc"})
        recent = [p for p in pulls if p.get("merged_at") and datetime.fromisoformat(p["merged_at"].replace("Z", "+00:00")).replace(tzinfo=None) >= since]

        review_times = []
        for pr in recent:
            created = datetime.fromisoformat(pr["created_at"].replace("Z", "+00:00")).replace(tzinfo=None)
            merged = datetime.fromisoformat(pr["merged_at"].replace("Z", "+00:00")).replace(tzinfo=None)
            review_hours = (merged - created).total_seconds() / 3600
            review_times.append(review_hours)

        return {
            "merged_prs": len(recent),
            "avg_review_time_hours": round(statistics.mean(review_times), 1) if review_times else 0,
            "median_review_time_hours": round(statistics.median(review_times), 1) if review_times else 0,
        }

    # ── E: Efficiency ──
    def collect_efficiency(self, since: datetime) -> dict:
        """Метрики эффективности: время CI, ожидание."""
        runs = self._get("actions/runs", {"branch": "main", "status": "completed"})
        recent = [r for r in runs if datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).replace(tzinfo=None) >= since]

        durations = []
        for r in recent:
            created = datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).replace(tzinfo=None)
            updated = datetime.fromisoformat(r["updated_at"].replace("Z", "+00:00")).replace(tzinfo=None)
            duration_min = (updated - created).total_seconds() / 60
            if 0 < duration_min < 480:  # отфильтровать аномалии > 8 часов
                durations.append(duration_min)

        return {
            "avg_pipeline_minutes": round(statistics.mean(durations), 1) if durations else 0,
            "median_pipeline_minutes": round(statistics.median(durations), 1) if durations else 0,
            "p90_pipeline_minutes": round(sorted(durations)[int(len(durations) * 0.9)], 1) if durations else 0,
        }

    # ── Полный отчёт ──
    def collect_all(self, period_days: int = 30, survey_file: str = None) -> SPACEReport:
        since = datetime.utcnow() - timedelta(days=period_days)
        return SPACEReport(
            period=f"{since.date()} — {datetime.utcnow().date()}",
            satisfaction=self.collect_satisfaction(survey_file),
            performance=self.collect_performance(since),
            activity=self.collect_activity(since),
            communication=self.collect_communication(since),
            efficiency=self.collect_efficiency(since),
        )


if __name__ == "__main__":
    # Демо-режим без API
    print("\n  SPACE Metrics Report (demo)")
    print("=" * 50)
    demo = SPACEReport(
        period="2025-02-10 — 2025-03-10",
        satisfaction={"avg_score": 3.8, "responses_count": 12, "nps": 42.0},
        performance={"total_runs": 150, "successful_runs": 142, "success_rate": 94.7},
        activity={"total_commits": 120, "total_pull_requests": 25, "unique_contributors": 8},
        communication={"merged_prs": 22, "avg_review_time_hours": 4.2, "median_review_time_hours": 2.5},
        efficiency={"avg_pipeline_minutes": 8.3, "median_pipeline_minutes": 7.1, "p90_pipeline_minutes": 12.5},
    )
    print(json.dumps(asdict(demo), indent=2, ensure_ascii=False))
