"""
devex_survey.py — Обработка и анализ опросов Developer Experience.

Три измерения DevEx:
  - Feedback Loops (скорость обратной связи)
  - Cognitive Load (когнитивная нагрузка)
  - Flow State (состояние потока)

Использование:
    python scripts/devex_survey.py --input examples/devex_responses.json
"""

import json
import statistics
from dataclasses import dataclass


@dataclass
class DevExScores:
    feedback_loops: float      # 1-5
    cognitive_load: float      # 1-5 (инвертировано: 5 = низкая нагрузка)
    flow_state: float          # 1-5
    overall: float             # среднее

    @property
    def grade(self) -> str:
        if self.overall >= 4.0:
            return "A — Отличный DevEx"
        elif self.overall >= 3.5:
            return "B — Хороший DevEx"
        elif self.overall >= 3.0:
            return "C — Удовлетворительный DevEx"
        elif self.overall >= 2.0:
            return "D — Требует улучшения"
        else:
            return "F — Критический"


class DevExAnalyzer:
    """Анализатор опросов Developer Experience."""

    QUESTIONS = {
        "feedback_loops": [
            "Как быстро вы получаете результаты CI/CD после push?",
            "Как быстро вы получаете первое ревью на PR?",
            "Насколько быстро вы узнаёте об ошибках в production?",
            "Как оцениваете скорость развёртывания в staging?",
        ],
        "cognitive_load": [
            "Насколько легко настроить локальное окружение разработки?",
            "Насколько понятна архитектура проекта?",
            "Как оцениваете качество документации?",
            "Сколько инструментов нужно использовать для типичной задачи?",
        ],
        "flow_state": [
            "Как часто вас прерывают во время работы?",
            "Есть ли у вас блоки непрерывного времени для кодинга (>2ч)?",
            "Как часто вы переключаетесь между несколькими проектами?",
            "Насколько совещания мешают вашей продуктивности?",
        ],
    }

    def __init__(self):
        self.responses: list[dict] = []

    def load_responses(self, filepath: str):
        with open(filepath) as f:
            data = json.load(f)
        self.responses = data.get("responses", [])

    def analyze(self) -> DevExScores:
        if not self.responses:
            return DevExScores(0, 0, 0, 0)

        fl_scores, cl_scores, fs_scores = [], [], []

        for resp in self.responses:
            fl_scores.append(statistics.mean(resp.get("feedback_loops", [3, 3, 3, 3])))
            cl_scores.append(statistics.mean(resp.get("cognitive_load", [3, 3, 3, 3])))
            fs_scores.append(statistics.mean(resp.get("flow_state", [3, 3, 3, 3])))

        fl = round(statistics.mean(fl_scores), 2)
        cl = round(statistics.mean(cl_scores), 2)
        fs = round(statistics.mean(fs_scores), 2)
        overall = round((fl + cl + fs) / 3, 2)

        return DevExScores(feedback_loops=fl, cognitive_load=cl, flow_state=fs, overall=overall)

    def identify_bottlenecks(self) -> list[str]:
        """Выявить основные проблемы DevEx."""
        scores = self.analyze()
        bottlenecks = []
        if scores.feedback_loops < 3.0:
            bottlenecks.append("Медленные циклы обратной связи (CI/CD, ревью)")
        if scores.cognitive_load < 3.0:
            bottlenecks.append("Высокая когнитивная нагрузка (сложность, документация)")
        if scores.flow_state < 3.0:
            bottlenecks.append("Частые прерывания (совещания, переключения)")
        return bottlenecks

    def recommendations(self) -> list[str]:
        """Рекомендации по улучшению DevEx."""
        scores = self.analyze()
        recs = []
        if scores.feedback_loops < 3.5:
            recs.append("Оптимизировать CI-пайплайн (цель: < 10 мин)")
            recs.append("Настроить автоматические уведомления о результатах тестов")
        if scores.cognitive_load < 3.5:
            recs.append("Улучшить документацию и onboarding-процесс")
            recs.append("Стандартизировать инструменты через Platform Engineering")
        if scores.flow_state < 3.5:
            recs.append("Ввести 'no-meeting' блоки (например, утро без совещаний)")
            recs.append("Минимизировать переключения между проектами")
        return recs


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="DevEx Survey Analyzer")
    parser.add_argument("--input", default="examples/devex_responses.json")
    args = parser.parse_args()

    analyzer = DevExAnalyzer()
    try:
        analyzer.load_responses(args.input)
    except FileNotFoundError:
        # Демо-данные
        analyzer.responses = [
            {"feedback_loops": [4, 3, 4, 3], "cognitive_load": [3, 4, 2, 3], "flow_state": [3, 4, 3, 2]},
            {"feedback_loops": [3, 3, 3, 4], "cognitive_load": [4, 3, 3, 3], "flow_state": [4, 3, 2, 3]},
            {"feedback_loops": [4, 4, 3, 4], "cognitive_load": [3, 3, 4, 3], "flow_state": [3, 4, 3, 3]},
        ]

    scores = analyzer.analyze()
    print(f"\n  DevEx Analysis")
    print("=" * 50)
    print(f"  Feedback Loops:   {scores.feedback_loops}/5")
    print(f"  Cognitive Load:   {scores.cognitive_load}/5")
    print(f"  Flow State:       {scores.flow_state}/5")
    print(f"  Overall:          {scores.overall}/5 — {scores.grade}")
    print()
    bottlenecks = analyzer.identify_bottlenecks()
    if bottlenecks:
        print("  Проблемы:")
        for b in bottlenecks:
            print(f"    ⚠ {b}")
    recs = analyzer.recommendations()
    if recs:
        print("  Рекомендации:")
        for r in recs:
            print(f"    → {r}")
