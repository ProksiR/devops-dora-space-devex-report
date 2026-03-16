"""Unit-тесты для SPACE-метрик."""
import pytest
import json

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from scripts.space_metrics import SPACEMetrics


class TestSPACESatisfaction:
    def test_load_survey(self):
        metrics = SPACEMetrics()
        result = metrics.collect_satisfaction("examples/space_survey.json")
        assert result["avg_score"] > 0
        assert result["responses_count"] == 6
        assert "nps" in result

    def test_nps_calculation(self):
        scores = [5, 5, 4, 4, 3, 2, 1]
        nps = SPACEMetrics._calc_nps(scores)
        # promoters: 4/7, detractors: 2/7
        expected = (4/7 * 100) - (2/7 * 100)
        assert nps == pytest.approx(expected, abs=0.1)

    def test_empty_survey(self):
        metrics = SPACEMetrics()
        result = metrics.collect_satisfaction()
        assert result["avg_score"] == 0
