"""
Offline tests for skipping iCIMS while none of its career sites resolve.
No network: socket.getaddrinfo is replaced.

Run from the repository root:
    python -m scripts.tests.test_suite.test_icims
"""

import socket
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import scraper

COMPANIES = {"a", "b", "c", "d", "e", "f", "g"}


def _run_main(resolving):
    """Runs main() with only these companies' sites resolving. Returns the
    companies iCIMS was fetched for, and all companies given to save_results."""
    fetched = {}

    def lookup(host, port):
        if host not in {f"careers-{slug}.icims.com" for slug in resolving}:
            raise socket.gaierror("Name or service not known")

    def fake_fetch(companies, fetcher, name):
        fetched[name] = companies
        return {}, []

    with mock.patch.object(socket, "getaddrinfo", lookup), mock.patch.multiple(
        scraper,
        load_companies=lambda path: set(COMPANIES) if path == scraper.ICIMS_FILE else set(),
        load_paylocity=lambda path: set(),
        fetch_all_jobs=fake_fetch,
        fetch_workable_jobs=lambda: ({}, []),
        fetch_join_jobs=lambda: ({}, []),
        save_results=mock.DEFAULT,
    ) as mocks:
        scraper.main()
    return fetched["iCIMS"], mocks["save_results"].call_args.args[0]


def test_skipped_when_no_site_resolves():
    fetched, all_companies = _run_main(resolving=set())
    assert fetched == set(), fetched
    assert all_companies == COMPANIES, "the company total must not change"


def test_every_company_is_fetched_when_sites_resolve():
    assert _run_main(resolving=COMPANIES)[0] == COMPANIES


def test_companies_that_left_do_not_skip_the_rest():
    # 5 of 7 are sampled, so with 4 gone at least one sample still resolves.
    assert _run_main(resolving={"a", "b", "c"})[0] == COMPANIES


def main():
    passed, failed = 0, 0
    for t in (
        test_skipped_when_no_site_resolves,
        test_every_company_is_fetched_when_sites_resolve,
        test_companies_that_left_do_not_skip_the_rest,
    ):
        try:
            t()
            print(f"  PASS  {t.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"  FAIL  {t.__name__}: {e}")
            failed += 1
    print(f"iCIMS tests: {passed} passed, {failed} failed")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
