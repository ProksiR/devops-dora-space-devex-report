"""
deploy_frequency.py — Расчёт Deployment Frequency.

Deployment Frequency = количество успешных деплоев / период (в неделях)

Использование:
    python scripts/deploy_frequency.py --repo owner/repo --days 30
"""

from datetime import datetime, timedelta
from collections import Counter


class DeployFrequencyAnalyzer:
    """Анализатор частоты развертывания."""

    def __init__(self):
        self.deployments: list[dict] = []

    def add_deployment(self, timestamp: datetime, status: str = "success", environment: str = "production"):
        self.deployments.append({
            "timestamp": timestamp,
            "status": status,
            "environment": environment,
        })

    @property
    def successful(self) -> list[dict]:
        return [d for d in self.deployments if d["status"] == "success"]

    def frequency_per_week(self, period_days: int = 30) -> float:
        """Среднее количество деплоев в неделю."""
        weeks = max(period_days / 7, 1)
        return round(len(self.successful) / weeks, 2)

    def frequency_per_day(self, period_days: int = 30) -> float:
        """Среднее количество деплоев в день."""
        return round(len(self.successful) / max(period_days, 1), 2)

    def by_day_of_week(self) -> dict[str, int]:
        """Распределение деплоев по дням недели."""
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        counter = Counter()
        for d in self.successful:
            day_name = days[d["timestamp"].weekday()]
            counter[day_name] += 1
        return {day: counter.get(day, 0) for day in days}

    def by_hour(self) -> dict[int, int]:
        """Распределение деплоев по часам."""
        counter = Counter()
        for d in self.successful:
            counter[d["timestamp"].hour] += 1
        return dict(sorted(counter.items()))

    def trend(self, window_weeks: int = 4) -> list[dict]:
        """Тренд деплоев по неделям."""
        if not self.successful:
            return []

        sorted_deps = sorted(self.successful, key=lambda x: x["timestamp"])
        start = sorted_deps[0]["timestamp"]
        weeks = []

        for w in range(window_weeks):
            week_start = start + timedelta(weeks=w)
            week_end = week_start + timedelta(weeks=1)
            count = sum(1 for d in sorted_deps if week_start <= d["timestamp"] < week_end)
            weeks.append({
                "week": w + 1,
                "start": week_start.strftime("%Y-%m-%d"),
                "deployments": count,
            })

        return weeks

    def classify(self, period_days: int = 30) -> str:
        """Классификация по DORA."""
        freq = self.frequency_per_day(period_days)
        if freq >= 1:
            return "elite"
        elif freq >= 1 / 7:
            return "high"
        elif freq >= 1 / 30:
            return "medium"
        else:
            return "low"


if __name__ == "__main__":
    # Демо с примерными данными
    analyzer = DeployFrequencyAnalyzer()

    # Генерация тестовых данных: 15 деплоев за неделю
    base = datetime(2025, 3, 10, 9, 0)
    deploy_schedule = [
        (0, 10), (0, 14), (0, 17),   # Понедельник: 3
        (1, 11), (1, 15),             # Вторник: 2
        (2, 9), (2, 12), (2, 15), (2, 17),  # Среда: 4
        (3, 10), (3, 14), (3, 16),    # Четверг: 3
        (4, 11), (4, 14), (4, 16),    # Пятница: 3
    ]

    for day_offset, hour in deploy_schedule:
        ts = base + timedelta(days=day_offset, hours=hour - 9)
        analyzer.add_deployment(ts)

    print("\n  Deployment Frequency Analysis")
    print("=" * 45)
    print(f"  Всего деплоев:   {len(analyzer.successful)}")
    print(f"  В неделю:        {analyzer.frequency_per_week(7)}")
    print(f"  В день:          {analyzer.frequency_per_day(7)}")
    print(f"  Классификация:   {analyzer.classify(7).upper()}")
    print()
    print("  По дням недели:")
    for day, count in analyzer.by_day_of_week().items():
        bar = "\u2588" * count
        print(f"    {day}: {bar} ({count})")
