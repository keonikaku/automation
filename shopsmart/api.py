"""The practice site's public JSON API, driven through Playwright.

The site publishes a small REST API beside its storefront. This module wraps
the one endpoint the suite uses — the full product list — so that a test can
take a fact from the API and check that the UI agrees with it.

Playwright's own ``APIRequestContext`` is the HTTP client. That keeps the
dependency list unchanged (no ``requests``, no ``httpx``) and puts API calls in
the same trace and timeout model as the browser.

Parsing is split from the HTTP call on purpose: :func:`parse_products` is a
pure function of a string, so its rules are unit-tested without the network.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass

from playwright.sync_api import APIRequestContext


@dataclass(frozen=True)
class ApiProduct:
    """One product as the API reports it."""

    id: int
    name: str
    price: str
    brand: str


class ApiError(AssertionError):
    """The API answered, but not with what its contract promises.

    An ``AssertionError`` subclass so that pytest reports it as a test failure
    with the message intact, not as an error in the harness.
    """


def parse_products(body: str) -> list[ApiProduct]:
    """Parse a ``/api/productsList`` response body.

    The site sends this JSON with a ``text/html`` content type and repeats the
    status inside the body as ``responseCode``, so the body is decoded by hand
    and the inner code is checked rather than trusted.
    """
    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise ApiError(f"productsList did not return JSON: {body[:120]!r}") from exc

    if payload.get("responseCode") != 200:
        raise ApiError(f"productsList reported responseCode={payload.get('responseCode')}")

    products = payload.get("products")
    if not isinstance(products, list) or not products:
        raise ApiError("productsList returned no products")

    return [
        ApiProduct(
            id=int(item["id"]),
            name=str(item["name"]).strip(),
            price=str(item["price"]).strip(),
            brand=str(item["brand"]).strip(),
        )
        for item in products
    ]


def first_uniquely_named(products: list[ApiProduct]) -> ApiProduct:
    """The first product whose name no other product shares.

    Deterministic rather than random: a failure has to be reproducible from
    the log line alone. And unique, because the UI check matches a result card
    by name — a duplicated name would let the test pass on the wrong product.
    """
    names = Counter(product.name for product in products)
    for product in products:
        if names[product.name] == 1:
            return product
    raise ApiError("every product name in the catalogue is duplicated")


class ProductsApi:
    """``GET /api/productsList``."""

    PATH = "/api/productsList"

    def __init__(self, request: APIRequestContext, base_url: str) -> None:
        self.request = request
        self.base_url = base_url

    @property
    def url(self) -> str:
        return f"{self.base_url}{self.PATH}"

    def list_products(self) -> list[ApiProduct]:
        response = self.request.get(self.url)
        if not response.ok:
            raise ApiError(f"GET {self.url} returned HTTP {response.status}")
        return parse_products(response.text())
