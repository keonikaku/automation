"""API and UI agreement: what the product API reports, the storefront shows."""

from __future__ import annotations

from playwright.sync_api import expect

from shopsmart.api import ProductsApi, first_uniquely_named
from shopsmart.pages import ProductsPage


def test_12_api_product_is_searchable_in_ui(page, api_request, settings):
    """Take a product from GET /api/productsList — verify UI search finds it.

    The API and the storefront are two views of one catalogue. This test takes
    a product from the first and asserts the second agrees: searching the
    product's exact name returns a result card with that name, at the price
    the API reported.

    The product is chosen deterministically (the first with a unique name), so
    a failure reproduces from the log line. The API call goes through a
    Playwright request context with no shared cookies, so the two halves of
    the test cannot vouch for each other.
    """
    product = first_uniquely_named(
        ProductsApi(api_request, settings.base_url).list_products()
    )
    print(f"API product under test: id={product.id} name={product.name!r} {product.price}")

    products = ProductsPage(page, settings.base_url).open()
    products.search(product.name)

    expect(products.results_heading).to_be_visible()
    expect(products.result_card(product.name)).to_have_count(1)
    expect(products.result_price(product.name)).to_have_text(product.price)
