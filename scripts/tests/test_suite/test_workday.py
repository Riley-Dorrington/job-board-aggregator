"""
Offline tests for Workday paging (fetch_company_jobs_workday). No network and
no real waiting: each test serves pages shaped like Workday's jobs endpoint.

Run from the repository root:
    python -m scripts.tests.test_suite.test_workday
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import scraper

SLUG = "acme|wd12|careers"


class FakeResponse:
    def __init__(self, status=200, headers=None, data=None):
        self.status_code = status
        self.headers = headers or {}
        self.data = data

    def json(self):
        if isinstance(self.data, Exception):
            raise self.data
        return self.data


CHALLENGE = FakeResponse(429, {"Cf-Mitigated": "challenge"})
TIMEOUT = scraper.requests.ReadTimeout("timed out")
NOT_JSON = FakeResponse(data=ValueError("not JSON"))


def fetch(count, totals, refuse_from=None, failures=None):
    """Fetch a company with `count` jobs. Page n reports totals[n], and the
    last entry repeats. Pages from `refuse_from` on are a Cloudflare challenge.
    `failures` maps a page to what its first requests get instead of jobs.
    Returns (jobs, status, offsets requested)."""
    offsets = []
    failures = {page: list(queue) for page, queue in (failures or {}).items()}

    def post(url, json, **kwargs):
        offset = json["offset"]
        offsets.append(offset)
        page = offset // json["limit"]
        if refuse_from is not None and page >= refuse_from:
            return CHALLENGE
        if failures.get(page):
            failure = failures[page].pop(0)
            if isinstance(failure, Exception):
                raise failure
            return failure
        ids = range(offset, min(offset + json["limit"], count))
        return FakeResponse(data={
            "total": totals[min(page, len(totals) - 1)],
            "jobPostings": [{"title": f"Job {i}", "externalPath": f"/job/x/{i}"} for i in ids],
        })

    originals = scraper.requests.post, scraper.time.sleep
    scraper.requests.post, scraper.time.sleep = post, lambda seconds: None
    try:
        slug, jobs, status = scraper.fetch_company_jobs_workday(SLUG)
    finally:
        scraper.requests.post, scraper.time.sleep = originals
    assert slug == SLUG
    assert len({j["url"] for j in jobs}) == len(jobs), "a job was returned twice"
    return len(jobs), status, offsets


def test_later_pages_with_total_zero_are_kept():
    assert fetch(74, [74, 0]) == (74, 200, [0, 20, 40, 60])


def test_later_pages_with_the_same_total_are_kept():
    assert fetch(45, [45]) == (45, 200, [0, 20, 40])


def test_total_that_changes_between_pages_does_not_stop_paging():
    assert fetch(45, [45, 46]) == (45, 200, [0, 20, 40])


def test_stops_after_a_full_last_page():
    assert fetch(40, [40, 0]) == (40, 200, [0, 20])


def test_single_page_makes_one_request():
    assert fetch(8, [8]) == (8, 200, [0])


def test_empty_page_stops_even_if_the_total_is_too_high():
    assert fetch(20, [500, 0]) == (20, 200, [0, 20])


def test_challenge_on_a_later_page_keeps_the_earlier_ones():
    assert fetch(74, [74, 0], refuse_from=2) == (40, "challenge", [0, 20, 40])


def test_failed_later_page_is_retried():
    for failure in (TIMEOUT, NOT_JSON):
        assert fetch(45, [45, 0], failures={1: [failure]}) == (45, 200, [0, 20, 20, 40])


def test_later_page_that_keeps_failing_keeps_the_earlier_ones():
    for failure in (TIMEOUT, NOT_JSON):
        assert fetch(74, [74, 0], failures={2: [failure] * 3}) == (40, None, [0, 20, 40, 40, 40])


def test_failed_first_page_is_not_retried():
    assert fetch(45, [45], failures={0: [TIMEOUT]}) == (0, None, [0])


def run_unit_tests():
    tests = [v for k, v in globals().items() if k.startswith("test_") and callable(v)]
    passed, failed = 0, []
    for t in tests:
        try:
            t()
            print(f"  PASS  {t.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"  FAIL  {t.__name__}: {e}")
            failed.append(t.__name__)
    return passed, failed


def main():
    passed, failed = run_unit_tests()
    print(f"Workday unit tests: {passed} passed, {len(failed)} failed")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
