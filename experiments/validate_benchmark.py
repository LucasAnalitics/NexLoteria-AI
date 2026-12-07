"""Reproduce the synthetic benchmark examples; never use for real decisions."""
import json
from test_benchmark import fixture
from app.analytics.benchmark import benchmark
from app.analytics.probability import MODALITIES


if __name__ == "__main__":
    print(json.dumps({
        "data_origin": "synthetic_only",
        "uniform_fixtures": [benchmark(fixture(name), name) for name in MODALITIES],
        "artificial_repetition": benchmark(fixture(repeated=True), "lotofacil"),
    }, ensure_ascii=False, indent=2, allow_nan=False))
