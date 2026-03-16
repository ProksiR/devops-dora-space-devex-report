"""
mttr.py — Расчёт Mean Time to Recovery (MTTR).

MTTR = Σ(время_восстановления) / количество_инцидентов

Использование:
    python scripts/mttr.py --repo owner/repo --days 30
"""

import statistics
from datetime import datetime, timedelta
from dataclasses import dataclass


@dataclass
class Incident:
    id: str
    title: str
    severity: str            # critical | major | minor
    started_at: datetime
    resolved_at: datetime

    @property
    def recovery_minutes(self) -> float:
        return (self.resolved_at - self.started_at).total_seconds() / 60

    @property
    def recovery_str(self) -> str:
        mins = self.recovery_minutes
        if mins < 60:
            return f"{mins:.0f} мин"
        hours = mins / 60
        return f"{hours:.1f} ч"


class MTTRAnalyzer:

    def __init__(self):
        self.incidents: list[Incident] = []

    def add_incident(self, id: str, title: str, severity: str, started_at: datetime, resolved_at: datetime):
        self.incidents.append(Incident(id=id, title=title, severity=severity, started_at=started_at, resolved_at=resolved_at))

    @property
    def recovery_times(self) -> list[float]:
        return [i.recovery_minutes for i in self.incidents]

    def mttr(self) -> float:
        """Среднее время восстановления (минуты)."""
        if not self.recovery_times:
            return 0.0
        return round(statistics.mean(self.recovery_times), 1)

    def mttr_by_severity(self) -> dict[str, float]:
        """MTTR по уровням severity."""
        grouped: dict[str, list[float]] = {}
        for i in self.incidents:
            grouped.setdefault(i.severity, []).append(i.recovery_minutes)
        return {sev: round(statistics.mean(times), 1) for sev, times in grouped.items()}

    def p50(self) -> float:
        return round(statistics.median(self.recovery_times), 1) if self.recovery_times else 0.0

    def p90(self) -> float:
        if not self.recovery_times:
            return 0.0
        s = sorted(self.recovery_times)
        return s[int(len(s) * 0.9)]

    def classify(self) -> str:
        m = self.mttr()
        if m <= 60:
            return "elite"
        elif m <= 1440:
            return "high"
        elif m <= 10080:
            return "medium"
        else:
            return "low"


if __name__ == "__main__":
    analyzer = MTTRAnalyzer()

    base = datetime(2025, 3, 10, 10, 0)
    test_incidents = [
        ("INC-001", "Database connection timeout", "critical", 0, 30),
        ("INC-002", "Memory leak in payment service", "major", 48, 68),
        ("INC-003", "SSL certificate expired", "minor", 96, 136),
    ]

    for id, title, sev, start_offset, end_offset in test_incidents:
        analyzer.add_incident(
            id=id, title=title, severity=sev,
            started_at=base + timedelta(hours=start_offset),
            resolved_at=base + timedelta(hours=start_offset) + timedelta(minutes=end_offset - start_offset),
        )

    # Пересчитаем — в примере время восстановления в минутах
    analyzer2 = MTTRAnalyzer()
    analyzer2.add_incident("INC-001", "DB timeout", "critical", base, base + timedelta(minutes=30))
    analyzer2.add_incident("INC-002", "Memory leak", "major", base + timedelta(days=1), base + timedelta(days=1, minutes=20))
    analyzer2.add_incident("INC-003", "SSL expired", "minor", base + timedelta(days=2), base + timedelta(days=2, minutes=40))

    print(f"\n  MTTR: {analyzer2.mttr()} мин")
    print(f"  P50:  {analyzer2.p50()} мин")
    print(f"  P90:  {analyzer2.p90()} мин")
    print(f"  Классификация: {analyzer2.classify().upper()}")
    print(f"\n  По severity: {analyzer2.mttr_by_severity()}")
