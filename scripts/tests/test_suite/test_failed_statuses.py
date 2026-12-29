"""
Offline tests for the failed/empty counts by HTTP status in fetch_all_jobs.

Run from the repository root:
    python -m scripts.tests.test_suite.test_failed_statuses
"""

import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import scraper


def test_failed_companies_are_counted_by_status():
    results = {"jobs": ([{}], 200), "empty": ([], 200), "slow1": ([], 429),
               "slow2": ([], 429), "timeout": ([], None)}
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        scraper.fetch_all_jobs(set(results), lambda slug: (slug, *results[slug]), "TEST")
    line = next(l for l in out.getvalue().splitlines() if "Failed/empty" in l)
    assert line.startswith("  Failed/empty: 4 "), line
    for count in ("200: 1", "429: 2", "None: 1"):
        assert count in line, line


def main():
    try:
        test_failed_companies_are_counted_by_status()
    except AssertionError as e:
        print(f"  FAIL  {e}\nFailed status tests: 0 passed, 1 failed")
        sys.exit(1)
    print("Failed status tests: 1 passed, 0 failed")


if __name__ == "__main__":
    main()
