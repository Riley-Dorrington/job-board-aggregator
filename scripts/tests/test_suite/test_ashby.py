"""
Offline tests for the Ashby fetcher (fetch_company_jobs_ashby). No network and
no real waiting: each test serves answers shaped like Ashby's public job board API.

Run from the repository root:
    python -m scripts.tests.test_suite.test_ashby
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import scraper


class FakeResponse:
    def __init__(self, status=200, jobs=None):
        self.status_code = status
        self.jobs = jobs or []

    def json(self):
        return {"jobs": self.jobs}


def _job(job_id="1", workplace="OnSite", **changes):
    return {"id": job_id, "title": "Engineer", "location": "Austin, TX", "workplaceType": workplace,
            "isRemote": workplace != "OnSite", "isListed": True,
            "publishedAt": "2026-12-09T17:27:28.840+00:00", **changes}


def fetch(*responses):
    """Fetch the board "acme", giving one response per request. Returns (jobs, status, urls requested)."""
    queue, urls = list(responses), []

    def get(url, **kwargs):
        urls.append(url)
        return queue.pop(0)

    originals = scraper.requests.get, scraper.time.sleep
    scraper.requests.get, scraper.time.sleep = get, lambda seconds: None
    try:
        slug, jobs, status = scraper.fetch_company_jobs_ashby("acme")
    finally:
        scraper.requests.get, scraper.time.sleep = originals
    assert slug == "acme"
    return jobs, status, urls


def test_reads_the_public_api_and_keeps_the_job_url():
    jobs, status, urls = fetch(FakeResponse(jobs=[_job("abc")]))
    assert urls == ["https://api.ashbyhq.com/posting-api/job-board/acme"], urls
    assert status == 200 and len(jobs) == 1
    assert jobs[0]["url"] == "https://jobs.ashbyhq.com/acme/abc", jobs[0]["url"]
    assert jobs[0]["updated_at"] == "2026-12-09T17:27:28.840+00:00"


def test_hybrid_jobs_are_not_remote():
    jobs, _, _ = fetch(FakeResponse(jobs=[_job("1", "Remote"), _job("2", "Hybrid"), _job("3", "OnSite")]))
    assert [j["remote"] for j in jobs] == [True, False, False], [j["remote"] for j in jobs]
    assert [j["workplaceType"] for j in jobs] == ["Remote", "Hybrid", "On-site"], [j["workplaceType"] for j in jobs]


def test_missing_location_and_workplace():
    jobs, _, _ = fetch(FakeResponse(jobs=[_job(workplace=None, location=None)]))
    assert jobs[0]["location"] == "Not specified" and not jobs[0]["remote"]


def test_unlisted_jobs_are_left_out():
    jobs, _, _ = fetch(FakeResponse(jobs=[_job("1"), _job("2", isListed=False)]))
    assert len(jobs) == 1, len(jobs)


def test_retries_a_rate_limit():
    jobs, status, urls = fetch(FakeResponse(429), FakeResponse(jobs=[_job()]))
    assert (len(jobs), status, len(urls)) == (1, 200, 2)


def test_a_404_is_not_retried_or_reported_as_dead():
    """fetch_all_jobs puts 404s on the dead list, but a company can turn its public API back on."""
    jobs, status, urls = fetch(FakeResponse(404))
    assert (jobs, status, len(urls)) == ([], "not found", 1), (jobs, status, len(urls))


def main():
    passed, failed = 0, 0
    for name, test in list(globals().items()):
        if not name.startswith("test_"):
            continue
        try:
            test()
            print(f"  PASS  {name}")
            passed += 1
        except Exception as e:
            print(f"  FAIL  {name}: {e!r}")
            failed += 1
    print(f"Ashby tests: {passed} passed, {failed} failed")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
