"""Run pure-Python unit tests for risk_engine, checkpoints, weather, and recommendations."""

import sys
import unittest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from checkpoints.tests import CheckpointGenerationTests
from recommendations.tests import RecommendationTests
from risk_engine.tests import RiskEngineThresholdTests
from weather.tests import WeatherServiceTests


def main() -> int:
    suite = unittest.TestSuite()
    loader = unittest.TestLoader()
    for test_cls in (
        RiskEngineThresholdTests,
        CheckpointGenerationTests,
        WeatherServiceTests,
        RecommendationTests,
    ):
        suite.addTests(loader.loadTestsFromTestCase(test_cls))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
