"""The whole purchase funnel, signed in: login to order confirmation."""

from __future__ import annotations

from playwright.sync_api import expect

from shopsmart.pages import CardDetails, CartLine, LoginPage, ProductsPage

#: Searched by name and bought. Any product works; this one is the first in
#: the catalogue and has a name no other product shares.
PRODUCT = "Blue Top"


def test_14_purchase_funnel(ad_free_page, registered_account, settings):
    """Register, log in, search, add to cart, verify the cart, check out, pay.

    Registration is the ``registered_account`` fixture: a throwaway account
    created in its own browser context and deleted at teardown, so this test
    still has to log in for real.

    The price is never hardcoded. It is read from the search result and every
    later step must agree with it — the cart line, the line total at quantity
    one, and the checkout's total amount. A cart that drops the item, changes
    its price or miscounts the quantity fails here.

    Payment is the practice site's mock form; no money moves. Ads are blocked
    (``ad_free_page``) because an ad interstitial intercepted the Place Order
    click while this test was being written, and a six-page journey gives the
    ad network six chances to do it again.
    """
    page = ad_free_page

    login = LoginPage(page, settings.base_url).open()
    login.login(registered_account.email, registered_account.password)
    expect(login.logged_in_banner).to_contain_text(registered_account.name)

    products = ProductsPage(page, settings.base_url).open()
    products.search(PRODUCT)
    expect(products.result_card(PRODUCT)).to_have_count(1)
    price = products.result_price(PRODUCT).inner_text().strip()

    cart = products.add_to_cart(PRODUCT)
    expect(page).to_have_url(cart.url)
    assert cart.lines() == [CartLine(name=PRODUCT, price=price, quantity="1", total=price)]

    checkout = cart.checkout()
    expect(checkout.delivery_address).to_contain_text("Test Account")
    assert checkout.lines() == [
        CartLine(name=PRODUCT, price=price, quantity="1", total=price)
    ]
    expect(checkout.total_amount).to_have_text(price)

    payment = checkout.place_order()
    payment.pay(CardDetails())
    expect(payment.order_placed_confirmation).to_be_visible()
