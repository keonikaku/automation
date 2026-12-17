"""Visual regression on the product listing page."""

from __future__ import annotations

from shopsmart import visual
from shopsmart.pages import ProductsPage

SNAPSHOT = "products-first-row"


def test_13_products_first_row_matches_baseline(ad_free_page, settings):
    """The product listing's first row renders as the committed baseline.

    Scoped, deliberately, to the "All Products" heading and the first row of
    three product cards — not the full page. A full-page capture of this site
    is dominated by third-party ads: a sticky banner over the viewport, ad
    slots that change size between loads, and a vignette overlay. Ads are
    also blocked at the request level for this test (``ad_free_page``) and any
    surviving ad slot is masked, but the scope is what makes the comparison
    stable rather than lucky.

    What it catches: layout, colour, font and image changes in the grid, and
    a change to the first three products' names or prices — the catalogue is
    part of the rendered page. Baselines are per browser and per platform; see
    ``shopsmart.visual`` for why, and for how a missing one is handled.
    """
    products = ProductsPage(ad_free_page, settings.base_url).open()

    visual.assert_matches_snapshot(
        products.first_row_screenshot(),
        SNAPSHOT,
        update=settings.update_snapshots,
        browser=settings.browser,
    )
