"""
change_failure_rate.py — Расчёт Change Failure Rate.

CFR = (количество деплоев, вызвавших инциденты / общее количество деплоев) × 100%

Использование:
    python scripts/change_failure_rate.py --repo owner/repo --days 30
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Deployment:
    sha: str
    timestamp: datetime
    status: str  # success | failure | rollback
    caused_incident: bool = False


class ChangeFailureRateAnalyzer:

    def __init__(self):
        self.deployments: list[Deployment] = []

    def add_deployment(self, sha: str, timestamp: datetime, status: str = "success", caused_incident: bool = False):
        self.deployments.append(Deployment(sha=sha, timestamp=timestamp, status=status, caused_incident=caused_incident))

    @property
    def total(self) -> int:
        return len(self.deployments)

    @property
    def failed(self) -> list[Deployment]:
        return [d for d in self.deployments if d.caused_incident or d.status in ("failure", "rollback")]

    def rate(self) -> float:
        """CFR в процентах."""
        if self.total == 0:
            return 0.0
        return round((len(self.failed) / self.total) * 100, 1)

    def classify(self) -> str:
        r = self.rate()
        if r < 5:
            return "elite"
        elif r < 10:
            return "high"
        elif r < 15:
            return "medium"
        else:
            return "low"

    def failure_causes(self) -> dict[str, int]:
        """Группировка причин сбоев."""
        causes = {}
        for d in self.failed:
            cause = d.status
            causes[cause] = causes.get(cause, 0) + 1
        return causes


if __name__ == "__main__":
    analyzer = ChangeFailureRateAnalyzer()

    # Пример: 20 деплоев, 2 неудачных
    from datetime import timedelta
    base = datetime(2025, 3, 10, 10, 0)
    for i in range(20):
        status = "failure" if i in (7, 15) else "success"
        incident = i in (7, 15)
        analyzer.add_deployment(
            sha=f"sha_{i:03d}",
            timestamp=base + timedelta(hours=i * 4),
            status=status,
            caused_incident=incident,
        )

    print(f"\n  Change Failure Rate: {analyzer.rate()}%")
    print(f"  Всего деплоев:      {analyzer.total}")
    print(f"  Неудачных:          {len(analyzer.failed)}")
    print(f"  Классификация:      {analyzer.classify().upper()}")
