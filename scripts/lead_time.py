"""
lead_time.py — Расчёт Lead Time for Changes.

Lead Time = T(deploy) - T(commit)

Скрипт анализирует историю коммитов и деплоев,
строит распределение Lead Time и выявляет аномалии.

Использование:
    python scripts/lead_time.py --repo owner/repo --days 30
    python scripts/lead_time.py --csv examples/dora_metrics.csv
"""

import csv
import statistics
from datetime import datetime, timedelta
from dataclasses import dataclass


@dataclass
class LeadTimeRecord:
    commit_sha: str
    commit_time: datetime
    deploy_time: datetime
    lead_time_minutes: float

    @property
    def lead_time_str(self) -> str:
        hours = int(self.lead_time_minutes // 60)
        mins = int(self.lead_time_minutes % 60)
        return f"{hours}h {mins}m"


class LeadTimeAnalyzer:
    """Анализатор Lead Time for Changes."""

    def __init__(self):
        self.records: list[LeadTimeRecord] = []

    def add_record(self, commit_sha: str, commit_time: datetime, deploy_time: datetime):
        """Добавить запись коммит → деплой."""
        delta = (deploy_time - commit_time).total_seconds() / 60
        if delta < 0:
            raise ValueError(f"Deploy time раньше commit time: {commit_sha}")

        self.records.append(LeadTimeRecord(
            commit_sha=commit_sha,
            commit_time=commit_time,
            deploy_time=deploy_time,
            lead_time_minutes=round(delta, 1),
        ))

    def load_from_csv(self, filepath: str):
        """
        Загрузить данные из CSV.
        Формат: commit_time,deploy_time
        Время в формате HH:MM или ISO 8601.
        """
        with open(filepath, "r") as f:
            reader = csv.DictReader(f)
            base_date = datetime(2025, 3, 10)

            for i, row in enumerate(reader):
                ct_str = row["commit_time"].strip()
                dt_str = row["deploy_time"].strip()

                # Поддержка формата HH:MM (для примеров)
                if len(ct_str) <= 5:
                    h, m = map(int, ct_str.split(":"))
                    commit_t = base_date.replace(hour=h, minute=m)
                else:
                    commit_t = datetime.fromisoformat(ct_str)

                if len(dt_str) <= 5:
                    h, m = map(int, dt_str.split(":"))
                    deploy_t = base_date.replace(hour=h, minute=m)
                else:
                    deploy_t = datetime.fromisoformat(dt_str)

                self.add_record(
                    commit_sha=f"abc{i:04d}",
                    commit_time=commit_t,
                    deploy_time=deploy_t,
                )

    # ──────────────────────────────────────────────
    # Статистика
    # ──────────────────────────────────────────────

    @property
    def lead_times(self) -> list[float]:
        return [r.lead_time_minutes for r in self.records]

    def mean(self) -> float:
        """Среднее Lead Time (минуты)."""
        return round(statistics.mean(self.lead_times), 1) if self.lead_times else 0.0

    def median(self) -> float:
        """Медиана Lead Time (минуты)."""
        return round(statistics.median(self.lead_times), 1) if self.lead_times else 0.0

    def p90(self) -> float:
        """90-й перцентиль Lead Time."""
        if not self.lead_times:
            return 0.0
        sorted_lt = sorted(self.lead_times)
        idx = int(len(sorted_lt) * 0.9)
        return sorted_lt[min(idx, len(sorted_lt) - 1)]

    def stdev(self) -> float:
        """Стандартное отклонение."""
        return round(statistics.stdev(self.lead_times), 1) if len(self.lead_times) > 1 else 0.0

    def find_anomalies(self, threshold_multiplier: float = 2.0) -> list[LeadTimeRecord]:
        """Найти аномальные Lead Time (> mean + threshold * stdev)."""
        if len(self.lead_times) < 3:
            return []

        threshold = self.mean() + threshold_multiplier * self.stdev()
        return [r for r in self.records if r.lead_time_minutes > threshold]

    def report(self) -> dict:
        return {
            "total_records": len(self.records),
            "mean_minutes": self.mean(),
            "median_minutes": self.median(),
            "p90_minutes": self.p90(),
            "stdev_minutes": self.stdev(),
            "min_minutes": min(self.lead_times) if self.lead_times else 0,
            "max_minutes": max(self.lead_times) if self.lead_times else 0,
            "anomalies_count": len(self.find_anomalies()),
        }


# ──────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Lead Time for Changes — анализ")
    parser.add_argument("--csv", default="examples/dora_metrics.csv", help="CSV-файл с данными")
    args = parser.parse_args()

    analyzer = LeadTimeAnalyzer()
    analyzer.load_from_csv(args.csv)

    print("\n" + "=" * 50)
    print("  LEAD TIME FOR CHANGES — АНАЛИЗ")
    print("=" * 50)

    for r in analyzer.records:
        print(f"  {r.commit_time.strftime('%H:%M')} → {r.deploy_time.strftime('%H:%M')}  |  Lead Time: {r.lead_time_str}")

    print("-" * 50)
    stats = analyzer.report()
    print(f"  Среднее:    {stats['mean_minutes']} мин")
    print(f"  Медиана:    {stats['median_minutes']} мин")
    print(f"  P90:        {stats['p90_minutes']} мин")
    print(f"  Мин:        {stats['min_minutes']} мин")
    print(f"  Макс:       {stats['max_minutes']} мин")
    print(f"  Аномалий:   {stats['anomalies_count']}")
    print("=" * 50)
