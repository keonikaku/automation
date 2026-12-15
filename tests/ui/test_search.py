"""Product search: matching, partial and non-matching terms."""

from __future__ import annotations

from dataclasses import dataclass

import pytest
from playwright.sync_api import expect

from shopsmart.pages import ProductsPage

#: A string with no chance of matching a catalogue item.
NO_MATCH_TERM = "zzzznotaproduct"


def test_02_search(page, settings):
    """Search for a product — verify the results page displays matches."""
    products = ProductsPage(page, settings.base_url).open()
    products.search("dress")

    expect(products.results_heading).to_be_visible()
    assert products.result_count() > 0, "expected at least one result for 'dress'"


def test_10_search_no_results(page, settings):
    """Search a non-matching term — verify the results grid comes back empty.

    The 'Searched Products' heading renders whether or not anything matched, so
    asserting on the heading alone would pass even if the site returned the
    whole catalogue. The load-bearing assertion is the product-card count.
    """
    products = ProductsPage(page, settings.base_url).open()
    products.search(NO_MATCH_TERM)

    expect(products.results_heading).to_be_visible()
    assert products.result_count() == 0, (
        f"expected no results for {NO_MATCH_TERM!r}, "
        f"got {products.result_count()} product cards"
    )


@dataclass(frozen=True)
class SearchCase:
    """One row of the search table: a term and what the grid must show for it.

    ``min_results`` is a floor, not an exact count, because the catalogue is a
    third party's and may grow; zero means the grid must be exactly empty.
    ``names_contain_term`` is asserted only where it is true of the site: its
    search also matches category names, so "dress" legitimately returns
    "Sleeves Top and Short", whose name does not contain the term.
    """

    id: str
    term: str
    min_results: int
    names_contain_term: bool


SEARCH_CASES = [
    # A whole product word, exactly as the catalogue spells it.
    SearchCase(id="matching", term="Jeans", min_results=1, names_contain_term=True),
    # A fragment of that word in a different case: search is substring and
    # case-insensitive, so it must find the same products.
    SearchCase(id="partial", term="jea", min_results=1, names_contain_term=True),
    # Nothing in the catalogue contains this.
    SearchCase(id="no-match", term=NO_MATCH_TERM, min_results=0, names_contain_term=False),
]


@pytest.mark.parametrize("case", SEARCH_CASES, ids=lambda case: case.id)
def test_16_search_terms_return_the_expected_results(ad_free_page, settings, case):
    """Data-driven search: a matching term, a partial term, and a no-match term.

    The assertions are on the product-card count and on the names in the
    grid, never on the "Searched Products" heading, which renders whatever
    the result. The heading is still waited for, as a sync point: counting
    before the results page has rendered reads zero cards, which would fail
    a matching row and let the no-match row pass without searching at all.

    Ads are blocked (``ad_free_page``) because a search runs per row, and an
    ad interstitial over the search box or the submit click turned single
    rows red on the live site. Adding a row to ``SEARCH_CASES`` adds a test.
    """
    products = ProductsPage(ad_free_page, settings.base_url).open()
    products.search(case.term)
    expect(products.results_heading).to_be_visible()

    count = products.result_count()
    names = products.result_names()
    print(f"search {case.term!r}: {count} result(s) {names}")

    if case.min_results == 0:
        assert count == 0, f"expected no results for {case.term!r}, got {names}"
        return

    assert count >= case.min_results, (
        f"expected at least {case.min_results} result(s) for {case.term!r}, got {count}"
    )
    if case.names_contain_term:
        strays = [name for name in names if case.term.lower() not in name.lower()]
        assert not strays, f"results for {case.term!r} that do not contain it: {strays}"
