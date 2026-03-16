"""
git_activity.py — Анализ git-активности команды.

Собирает: коммиты, PR, ревью, авторы, частота.
Экспортирует данные для SPACE Activity метрик.

Использование:
    python scripts/git_activity.py --repo owner/repo --days 30
"""

import csv
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Optional
import os
import requests


class GitActivityAnalyzer:
    """Анализатор активности в Git-репозитории."""

    def __init__(self, github_token: str = None, repo: str = None):
        self.token = github_token or os.getenv("GITHUB_TOKEN", "")
        self.repo = repo or os.getenv("GITHUB_REPO", "")
        self.headers = {"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github.v3+json"}
        self.commits_data: list[dict] = []
        self.prs_data: list[dict] = []

    def _get(self, endpoint, params=None):
        url = f"https://api.github.com/repos/{self.repo}/{endpoint}"
        items, page = [], 1
        while True:
            r = requests.get(url, headers=self.headers, params={**(params or {}), "per_page": 100, "page": page}, timeout=30)
            r.raise_for_status()
            d = r.json()
            if isinstance(d, list):
                if not d: break
                items.extend(d)
                page += 1
            else:
                return d
        return items

    def collect(self, days: int = 30):
        since = (datetime.utcnow() - timedelta(days=days)).isoformat() + "Z"
        self.commits_data = self._get("commits", {"sha": "main", "since": since})
        self.prs_data = self._get("pulls", {"state": "all", "sort": "updated", "direction": "desc"})

    def commits_by_author(self) -> dict[str, int]:
        counter = Counter()
        for c in self.commits_data:
            author = c.get("author", {}).get("login", "unknown") if c.get("author") else "unknown"
            counter[author] += 1
        return dict(counter.most_common())

    def commits_by_day(self) -> dict[str, int]:
        counter = Counter()
        for c in self.commits_data:
            date = c["commit"]["author"]["date"][:10]
            counter[date] += 1
        return dict(sorted(counter.items()))

    def pr_stats(self) -> dict:
        opened = len([p for p in self.prs_data if p["state"] == "open"])
        merged = len([p for p in self.prs_data if p.get("merged_at")])
        closed = len([p for p in self.prs_data if p["state"] == "closed" and not p.get("merged_at")])
        return {"open": opened, "merged": merged, "closed_without_merge": closed, "total": len(self.prs_data)}

    def summary(self) -> dict:
        return {
            "total_commits": len(self.commits_data),
            "unique_authors": len(self.commits_by_author()),
            "pr_stats": self.pr_stats(),
            "commits_by_author": self.commits_by_author(),
        }

    def load_from_csv(self, filepath: str):
        """Загрузить данные из CSV для offline-анализа."""
        with open(filepath, "r") as f:
            reader = csv.DictReader(f)
            for row in reader:
                self.commits_data.append(row)
        print(f"Загружено {len(self.commits_data)} записей из {filepath}")

    def export_json(self, filepath: str):
        with open(filepath, "w") as f:
            json.dump(self.summary(), f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    # Демо
    analyzer = GitActivityAnalyzer()
    try:
        analyzer.load_from_csv("examples/dora_metrics.csv")
        print(f"\n  Total commits analyzed: {len(analyzer.commits_data)}")
    except FileNotFoundError:
        print("  Файл не найден. Используйте --repo для API-режима.")
