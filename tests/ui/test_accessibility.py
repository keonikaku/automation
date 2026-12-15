"""Accessibility: axe-core WCAG 2.1 A/AA scan of two key pages."""

from __future__ import annotations

import pytest

from shopsmart import accessibility
from shopsmart.pages import LoginPage, ProductsPage

PAGES = {
    "login": LoginPage,
    "products": ProductsPage,
}


@pytest.mark.parametrize("page_name", sorted(PAGES))
def test_15_no_new_serious_accessibility_violations(ad_free_page, settings, page_name):
    """Scan with axe-core — report every violation, fail only on new serious ones.

    The practice site does not meet WCAG 2.1 AA, and this test does not
    pretend it does. Asserting zero violations would fail on every run for
    reasons this repository cannot fix; asserting nothing would make the scan
    decoration. So the test does two things, and claims only those:

    1. It prints every WCAG A/AA violation axe finds, at every impact level,
       into the test output — the record of the page's actual state.
    2. It fails if a *critical* or *serious* violation appears that is not in
       the page's documented known list (``KNOWN_VIOLATIONS`` in
       ``shopsmart.accessibility``, recorded 2026-12-14, axe-core 4.14.1).

    It is a regression guard, not a compliance claim. Ads are blocked
    (``ad_free_page``) so the scan describes the site's own markup; with ads
    loaded, axe also reports the ad network's iframes.
    """
    page_object = PAGES[page_name](ad_free_page, settings.base_url).open()
    ad_free_page.wait_for_load_state("load")

    violations = accessibility.scan(ad_free_page)
    known = accessibility.KNOWN_VIOLATIONS[page_name]
    print(accessibility.report(page_name, violations))
    for rule in accessibility.resolved(violations, known):
        print(
            f"axe: {page_name}: known violation {rule!r} no longer occurs; tighten the list"
        )

    new = accessibility.unexpected(violations, known)
    assert not new, (
        f"new serious/critical accessibility violations on {page_object.url}:\n"
        + (
            "\n".join(
                f"  [{v.impact}] {v.rule}: {', '.join(targets)}" for v, targets in new
            )
        )
    )
