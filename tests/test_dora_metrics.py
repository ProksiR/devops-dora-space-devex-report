"""Unit-тесты для DORA-метрик."""
import pytest
from datetime import datetime, timedelta

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from scripts.lead_time import LeadTimeAnalyzer
from scripts.deploy_frequency import DeployFrequencyAnalyzer
from scripts.change_failure_rate import ChangeFailureRateAnalyzer
from scripts.mttr import MTTRAnalyzer


class TestLeadTime:
    def test_basic_calculation(self):
        analyzer = LeadTimeAnalyzer()
        commit = datetime(2025, 3, 10, 10, 0)
        deploy = datetime(2025, 3, 10, 11, 20)
        analyzer.add_record("abc123", commit, deploy)
        assert analyzer.mean() == 80.0  # 1h 20m = 80 min

    def test_multiple_records(self):
        analyzer = LeadTimeAnalyzer()
        base = datetime(2025, 3, 10, 10, 0)
        analyzer.add_record("a", base, base + timedelta(minutes=90))
        analyzer.add_record("b", base, base + timedelta(minutes=60))
        analyzer.add_record("c", base, base + timedelta(minutes=70))
        assert analyzer.mean() == pytest.approx(73.3, abs=0.1)
        assert analyzer.median() == 70.0

    def test_empty(self):
        analyzer = LeadTimeAnalyzer()
        assert analyzer.mean() == 0.0

    def test_negative_raises(self):
        analyzer = LeadTimeAnalyzer()
        with pytest.raises(ValueError):
            analyzer.add_record("x", datetime(2025, 3, 10, 12, 0), datetime(2025, 3, 10, 10, 0))

    def test_csv_loading(self):
        analyzer = LeadTimeAnalyzer()
        analyzer.load_from_csv("examples/dora_metrics.csv")
        assert len(analyzer.records) > 0
        assert analyzer.mean() > 0


class TestDeployFrequency:
    def test_weekly_frequency(self):
        analyzer = DeployFrequencyAnalyzer()
        base = datetime(2025, 3, 10, 10, 0)
        for i in range(15):
            analyzer.add_deployment(base + timedelta(hours=i * 8))
        assert analyzer.frequency_per_week(7) == pytest.approx(15.0, abs=0.1)

    def test_classification_elite(self):
        analyzer = DeployFrequencyAnalyzer()
        base = datetime(2025, 3, 10, 10, 0)
        for i in range(30):  # 30 deploys in 7 days
            analyzer.add_deployment(base + timedelta(hours=i * 4))
        assert analyzer.classify(7) == "elite"

    def test_classification_low(self):
        analyzer = DeployFrequencyAnalyzer()
        base = datetime(2025, 3, 10, 10, 0)
        analyzer.add_deployment(base)
        assert analyzer.classify(60) == "low"

    def test_empty(self):
        analyzer = DeployFrequencyAnalyzer()
        assert analyzer.frequency_per_week(7) == 0.0


class TestChangeFailureRate:
    def test_basic_cfr(self):
        analyzer = ChangeFailureRateAnalyzer()
        base = datetime(2025, 3, 10, 10, 0)
        for i in range(20):
            status = "failure" if i in (7, 15) else "success"
            analyzer.add_deployment(f"sha_{i}", base + timedelta(hours=i), status, status == "failure")
        assert analyzer.rate() == 10.0

    def test_zero_cfr(self):
        analyzer = ChangeFailureRateAnalyzer()
        base = datetime(2025, 3, 10, 10, 0)
        for i in range(10):
            analyzer.add_deployment(f"sha_{i}", base + timedelta(hours=i), "success")
        assert analyzer.rate() == 0.0

    def test_empty(self):
        analyzer = ChangeFailureRateAnalyzer()
        assert analyzer.rate() == 0.0


class TestMTTR:
    def test_basic_mttr(self):
        analyzer = MTTRAnalyzer()
        base = datetime(2025, 3, 10, 10, 0)
        analyzer.add_incident("1", "DB timeout", "critical", base, base + timedelta(minutes=30))
        analyzer.add_incident("2", "Memory leak", "major", base, base + timedelta(minutes=20))
        analyzer.add_incident("3", "SSL expired", "minor", base, base + timedelta(minutes=40))
        assert analyzer.mttr() == 30.0

    def test_classification(self):
        analyzer = MTTRAnalyzer()
        base = datetime(2025, 3, 10, 10, 0)
        analyzer.add_incident("1", "Fast fix", "minor", base, base + timedelta(minutes=15))
        assert analyzer.classify() == "elite"

    def test_empty(self):
        analyzer = MTTRAnalyzer()
        assert analyzer.mttr() == 0.0
