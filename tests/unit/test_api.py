"""Parsing rules for the product API wrapper — no network."""

from __future__ import annotations

import json

import pytest

from shopsmart.api import ApiError, ApiProduct, first_uniquely_named, parse_products


def body(products, code=200) -> str:
    return json.dumps({"responseCode": code, "products": products})


def item(id_, name, price="Rs. 100", brand="Polo"):
    return {"id": id_, "name": name, "price": price, "brand": brand, "category": {}}


def test_a_well_formed_body_parses_into_products():
    parsed = parse_products(body([item(1, " Blue Top ", "Rs. 500")]))
    assert parsed == [ApiProduct(id=1, name="Blue Top", price="Rs. 500", brand="Polo")]


def test_the_in_body_response_code_is_checked_not_trusted():
    """The site can answer HTTP 200 with an error code inside the body."""
    with pytest.raises(ApiError, match="responseCode=405"):
        parse_products(body([item(1, "Blue Top")], code=405))


@pytest.mark.parametrize("raw", ["<html>maintenance</html>", ""])
def test_a_non_json_body_is_a_clear_failure(raw):
    with pytest.raises(ApiError, match="did not return JSON"):
        parse_products(raw)


def test_an_empty_catalogue_is_a_failure_not_a_vacuous_pass():
    with pytest.raises(ApiError, match="no products"):
        parse_products(body([]))


def test_the_chosen_product_is_the_first_with_a_unique_name():
    products = parse_products(
        body([item(1, "Top"), item(2, "Top"), item(3, "Dress"), item(4, "Jeans")])
    )
    assert first_uniquely_named(products).id == 3


def test_a_catalogue_of_only_duplicates_cannot_be_used():
    products = parse_products(body([item(1, "Top"), item(2, "Top")]))
    with pytest.raises(ApiError, match="duplicated"):
        first_uniquely_named(products)
