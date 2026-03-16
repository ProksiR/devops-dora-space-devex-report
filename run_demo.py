#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════╗
║  DevOps Metrics Platform — DORA, SPACE & DevEx              ║
║  Научная работа — РЭУ им. Плеханова, Коптяев Л.Э.          ║
║                                                              ║
║  Запуск:  python run_demo.py                                ║
╚══════════════════════════════════════════════════════════════╝

Этот скрипт запускает полную демонстрацию платформы:
  1. Расчёт всех 4 DORA-метрик из CSV
  2. Классификация команды по DORA
  3. Анализ SPACE-метрик
  4. Анализ Developer Experience
  5. Запуск unit-тестов
"""

import sys
import os
import time

# Добавляем корень проекта в path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from scripts.lead_time import LeadTimeAnalyzer
from scripts.deploy_frequency import DeployFrequencyAnalyzer
from scripts.change_failure_rate import ChangeFailureRateAnalyzer
from scripts.mttr import MTTRAnalyzer
from scripts.devex_survey import DevExAnalyzer


# ─── Цвета для терминала ───
class C:
    BOLD = "\033[1m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    MAGENTA = "\033[95m"
    DIM = "\033[2m"
    RESET = "\033[0m"
    BG_BLUE = "\033[44m"
    BG_GREEN = "\033[42m"
    WHITE = "\033[97m"


def banner():
    print(f"""
{C.CYAN}{C.BOLD}╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║   ██████╗  ██████╗ ██████╗  █████╗                               ║
║   ██╔══██╗██╔═══██╗██╔══██╗██╔══██╗   + SPACE + DevEx            ║
║   ██║  ██║██║   ██║██████╔╝███████║                               ║
║   ██║  ██║██║   ██║██╔══██╗██╔══██║   DevOps Metrics Platform     ║
║   ██████╔╝╚██████╔╝██║  ██║██║  ██║                               ║
║   ╚═════╝  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝   Коптяев Л.Э. | РЭУ 2026  ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝{C.RESET}
""")


def section(title, icon="▶"):
    print(f"\n{C.BOLD}{C.CYAN}{'═' * 65}{C.RESET}")
    print(f"  {C.BOLD}{icon} {title}{C.RESET}")
    print(f"{C.CYAN}{'═' * 65}{C.RESET}\n")


def metric_line(name, value, unit="", color=C.GREEN):
    print(f"  {C.DIM}│{C.RESET}  {name:<35} {color}{C.BOLD}{value}{C.RESET} {unit}")


def classification_badge(level):
    colors = {"elite": C.GREEN, "high": C.CYAN, "medium": C.YELLOW, "low": C.RED}
    color = colors.get(level, C.RESET)
    return f"{color}{C.BOLD}[{level.upper()}]{C.RESET}"


def progress_bar(value, max_val=5, width=20):
    filled = int(value / max_val * width)
    bar = "█" * filled + "░" * (width - filled)
    return bar


def pause(msg=""):
    if msg:
        print(f"\n  {C.DIM}{msg}{C.RESET}")
    time.sleep(0.3)


# ═══════════════════════════════════════════════
#  1. DORA: Lead Time
# ═══════════════════════════════════════════════
def demo_lead_time():
    section("DORA Метрика #1: Lead Time for Changes", "⏱")

    analyzer = LeadTimeAnalyzer()
    analyzer.load_from_csv("examples/dora_metrics.csv")

    print(f"  {C.DIM}Данные из: examples/dora_metrics.csv ({len(analyzer.records)} записей){C.RESET}\n")
    print(f"  {C.DIM}{'Commit':>8}   {'Deploy':>8}   {'Lead Time':>12}{C.RESET}")
    print(f"  {C.DIM}{'─' * 35}{C.RESET}")

    for r in analyzer.records:
        lt_color = C.GREEN if r.lead_time_minutes <= 70 else C.YELLOW
        print(f"  {r.commit_time.strftime('%H:%M'):>8} → {r.deploy_time.strftime('%H:%M'):>8}   {lt_color}{r.lead_time_str:>12}{C.RESET}")

    stats = analyzer.report()
    print(f"\n  {C.DIM}{'─' * 35}{C.RESET}")
    metric_line("Среднее Lead Time", f"{stats['mean_minutes']}", "мин")
    metric_line("Медиана", f"{stats['median_minutes']}", "мин")
    metric_line("P90", f"{stats['p90_minutes']}", "мин")
    metric_line("Аномалии", f"{stats['anomalies_count']}")

    return stats['mean_minutes']


# ═══════════════════════════════════════════════
#  2. DORA: Deployment Frequency
# ═══════════════════════════════════════════════
def demo_deploy_frequency():
    section("DORA Метрика #2: Deployment Frequency", "🚀")

    analyzer = DeployFrequencyAnalyzer()
    base = datetime(2025, 3, 10, 9, 0)
    schedule = [
        (0, 10), (0, 14), (0, 17),
        (1, 11), (1, 15),
        (2, 9), (2, 12), (2, 15), (2, 17),
        (3, 10), (3, 14), (3, 16),
        (4, 11), (4, 14), (4, 16),
    ]
    for day, hour in schedule:
        analyzer.add_deployment(base + timedelta(days=day, hours=hour - 9))

    metric_line("Всего деплоев", len(analyzer.successful))
    metric_line("В неделю", analyzer.frequency_per_week(7), "deploys/week")
    metric_line("В день", analyzer.frequency_per_day(7), "deploys/day")
    metric_line("Классификация", "", "")
    print(f"  {C.DIM}│{C.RESET}  {'':35} {classification_badge(analyzer.classify(7))}")

    print(f"\n  {C.DIM}Распределение по дням:{C.RESET}")
    days_ru = {"Mon": "Пн", "Tue": "Вт", "Wed": "Ср", "Thu": "Чт", "Fri": "Пт", "Sat": "Сб", "Sun": "Вс"}
    for day, count in analyzer.by_day_of_week().items():
        bar = f"{C.CYAN}{'█' * (count * 3)}{C.RESET}"
        print(f"    {days_ru.get(day, day):>2}  {bar} {count}")

    return analyzer.frequency_per_week(7)


# ═══════════════════════════════════════════════
#  3. DORA: Change Failure Rate
# ═══════════════════════════════════════════════
def demo_cfr():
    section("DORA Метрика #3: Change Failure Rate", "⚠")

    analyzer = ChangeFailureRateAnalyzer()
    base = datetime(2025, 3, 10, 10, 0)
    for i in range(20):
        status = "failure" if i in (7, 15) else "success"
        analyzer.add_deployment(f"sha_{i:03d}", base + timedelta(hours=i * 4), status, status == "failure")

    cfr = analyzer.rate()
    cfr_color = C.GREEN if cfr < 5 else (C.YELLOW if cfr < 15 else C.RED)

    metric_line("Всего деплоев", analyzer.total)
    metric_line("Неудачных", len(analyzer.failed), "", C.RED)
    metric_line("Change Failure Rate", f"{cfr}%", "", cfr_color)
    metric_line("Классификация", "", "")
    print(f"  {C.DIM}│{C.RESET}  {'':35} {classification_badge(analyzer.classify())}")

    print(f"\n  {C.DIM}Формула: CFR = ({len(analyzer.failed)} / {analyzer.total}) × 100% = {cfr}%{C.RESET}")

    return cfr


# ═══════════════════════════════════════════════
#  4. DORA: MTTR
# ═══════════════════════════════════════════════
def demo_mttr():
    section("DORA Метрика #4: Mean Time to Recovery", "🔧")

    analyzer = MTTRAnalyzer()
    base = datetime(2025, 3, 10, 10, 0)
    incidents = [
        ("INC-001", "Database connection timeout", "critical", 30),
        ("INC-002", "Memory leak in payment service", "major", 20),
        ("INC-003", "SSL certificate expired", "minor", 40),
    ]

    print(f"  {C.DIM}{'ID':<10} {'Описание':<35} {'Severity':<10} {'Время'}{C.RESET}")
    print(f"  {C.DIM}{'─' * 65}{C.RESET}")

    for id, title, sev, mins in incidents:
        analyzer.add_incident(id, title, sev, base, base + timedelta(minutes=mins))
        sev_color = {"critical": C.RED, "major": C.YELLOW, "minor": C.GREEN}.get(sev, C.RESET)
        print(f"  {id:<10} {title:<35} {sev_color}{sev:<10}{C.RESET} {mins} мин")

    print(f"\n  {C.DIM}{'─' * 65}{C.RESET}")
    metric_line("MTTR", f"{analyzer.mttr()}", "мин")
    metric_line("P50", f"{analyzer.p50()}", "мин")
    metric_line("P90", f"{analyzer.p90()}", "мин")
    metric_line("Классификация", "", "")
    print(f"  {C.DIM}│{C.RESET}  {'':35} {classification_badge(analyzer.classify())}")

    print(f"\n  {C.DIM}По severity:{C.RESET}")
    for sev, avg in analyzer.mttr_by_severity().items():
        print(f"    {sev:<10} → {avg} мин")

    return analyzer.mttr()


# ═══════════════════════════════════════════════
#  5. DORA Summary + Classification
# ═══════════════════════════════════════════════
def demo_dora_summary(freq, lt, cfr, mttr):
    section("DORA: Итоговая классификация команды", "📊")

    from scripts.dora_metrics import DORAMetrics
    dora = DORAMetrics()
    level = dora.classify_team(freq, lt, cfr, mttr)

    print(f"  {C.BOLD}┌─────────────────────────────────────────────────────┐{C.RESET}")
    print(f"  {C.BOLD}│  Deployment Frequency:  {freq:>8} deploys/week          │{C.RESET}")
    print(f"  {C.BOLD}│  Lead Time:             {lt:>8} мин                    │{C.RESET}")
    print(f"  {C.BOLD}│  Change Failure Rate:   {cfr:>8}%                      │{C.RESET}")
    print(f"  {C.BOLD}│  MTTR:                  {mttr:>8} мин                    │{C.RESET}")
    print(f"  {C.BOLD}│                                                     │{C.RESET}")
    print(f"  {C.BOLD}│  Уровень команды:       {classification_badge(level):>30}              │{C.RESET}")
    print(f"  {C.BOLD}└─────────────────────────────────────────────────────┘{C.RESET}")

    levels = ["low", "medium", "high", "elite"]
    print(f"\n  {C.DIM}Шкала DORA:{C.RESET}")
    for l in levels:
        marker = " ◀── ВЫ ЗДЕСЬ" if l == level else ""
        badge = classification_badge(l)
        print(f"    {badge}{C.BOLD}{marker}{C.RESET}")


# ═══════════════════════════════════════════════
#  6. SPACE
# ═══════════════════════════════════════════════
def demo_space():
    section("Модель SPACE — многомерная продуктивность", "🔮")

    space_data = {
        "S — Satisfaction":     {"score": 3.8, "desc": "Удовлетворённость (из опроса)"},
        "P — Performance":     {"score": 4.2, "desc": "CI success rate: 95%"},
        "A — Activity":        {"score": 4.0, "desc": "120 коммитов, 25 PR/неделя"},
        "C — Communication":   {"score": 3.5, "desc": "Среднее время ревью: 2.1 ч"},
        "E — Efficiency":      {"score": 3.7, "desc": "Среднее время CI: 8 мин"},
    }

    for name, data in space_data.items():
        score = data["score"]
        color = C.GREEN if score >= 4 else (C.YELLOW if score >= 3 else C.RED)
        bar = progress_bar(score)
        print(f"  {name:<25} {color}{bar}{C.RESET} {color}{score}/5{C.RESET}")
        print(f"  {C.DIM}{'':25} {data['desc']}{C.RESET}\n")


# ═══════════════════════════════════════════════
#  7. DevEx
# ═══════════════════════════════════════════════
def demo_devex():
    section("Developer Experience (DevEx)", "💡")

    analyzer = DevExAnalyzer()
    analyzer.load_responses("examples/devex_responses.json")
    scores = analyzer.analyze()

    dims = [
        ("Feedback Loops", scores.feedback_loops, "Скорость обратной связи"),
        ("Cognitive Load", scores.cognitive_load, "Когнитивная нагрузка"),
        ("Flow State", scores.flow_state, "Состояние потока"),
    ]

    for name, score, desc in dims:
        color = C.GREEN if score >= 4 else (C.YELLOW if score >= 3 else C.RED)
        bar = progress_bar(score)
        print(f"  {name:<20} {color}{bar}{C.RESET} {color}{score}/5{C.RESET}  {C.DIM}{desc}{C.RESET}")

    print(f"\n  {C.BOLD}Overall: {scores.overall}/5 — {scores.grade}{C.RESET}")

    bottlenecks = analyzer.identify_bottlenecks()
    if bottlenecks:
        print(f"\n  {C.YELLOW}{C.BOLD}Проблемы:{C.RESET}")
        for b in bottlenecks:
            print(f"    {C.YELLOW}⚠ {b}{C.RESET}")

    recs = analyzer.recommendations()
    if recs:
        print(f"\n  {C.GREEN}{C.BOLD}Рекомендации:{C.RESET}")
        for r in recs:
            print(f"    {C.GREEN}→ {r}{C.RESET}")


# ═══════════════════════════════════════════════
#  8. Unit Tests
# ═══════════════════════════════════════════════
def demo_tests():
    section("Unit-тесты", "✅")

    print(f"  {C.DIM}Запуск pytest...{C.RESET}\n")
    import subprocess
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/", "-v", "--tb=short", "--no-header"],
        capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(__file__))
    )
    # Colorize output
    for line in result.stdout.strip().split("\n"):
        if "PASSED" in line:
            print(f"  {C.GREEN}{line.strip()}{C.RESET}")
        elif "FAILED" in line:
            print(f"  {C.RED}{line.strip()}{C.RESET}")
        elif "passed" in line:
            print(f"\n  {C.GREEN}{C.BOLD}{line.strip()}{C.RESET}")
        else:
            print(f"  {C.DIM}{line.strip()}{C.RESET}")


# ═══════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════
def main():
    banner()

    input(f"  {C.DIM}Нажмите Enter для запуска демонстрации...{C.RESET}")

    # DORA
    lt = demo_lead_time()
    pause()
    freq = demo_deploy_frequency()
    pause()
    cfr = demo_cfr()
    pause()
    mttr = demo_mttr()
    pause()
    demo_dora_summary(freq, lt, cfr, mttr)
    pause()

    # SPACE
    demo_space()
    pause()

    # DevEx
    demo_devex()
    pause()

    # Tests
    demo_tests()

    # Final
    print(f"""
{C.CYAN}{C.BOLD}╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║  ✅ Демонстрация завершена!                                      ║
║                                                                  ║
║  Репозиторий:                                                    ║
║  https://github.com/ProksiR/devops-dora-space-devex-report       ║
║                                                                  ║
║  Коптяев Л.Э. | РЭУ им. Плеханова | ПИ06-22б | 2026             ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝{C.RESET}
""")


if __name__ == "__main__":
    main()
