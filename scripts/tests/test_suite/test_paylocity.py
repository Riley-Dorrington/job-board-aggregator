"""
Offline tests for how merge_data.py tells Paylocity jobs apart. No network.

Run from the repository root:
    python -m scripts.tests.test_suite.test_paylocity
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from merge_data import get_dedup_key

BASE = "https://recruiting.paylocity.com/recruiting"


def _job(url, title="Sales Associate"):
    # The chunks that merge_data.py reads carry no "id" field.
    return {"ats": "Paylocity", "company": "Acme", "title": title, "url": url}


def test_same_title_is_not_the_same_job():
    a = _job(f"{BASE}/Jobs/Details/1")
    b = _job(f"{BASE}/Jobs/Details/2")
    assert get_dedup_key(a) != get_dedup_key(b)


def test_jobs_without_an_id_are_told_apart_by_title():
    listing = f"{BASE}/jobs/All/some-guid/"
    a, b = _job(listing), _job(listing, title="Cashier")
    assert get_dedup_key(a) != get_dedup_key(b)


def main():
    passed, failed = 0, 0
    for t in (test_same_title_is_not_the_same_job, test_jobs_without_an_id_are_told_apart_by_title):
        try:
            t()
            print(f"  PASS  {t.__name__}")
            passed += 1
        except AssertionError:
            print(f"  FAIL  {t.__name__}")
            failed += 1
    print(f"Paylocity tests: {passed} passed, {failed} failed")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
