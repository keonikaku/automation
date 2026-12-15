"""Shopping cart page (``/view_cart``)."""

from __future__ import annotations

from dataclasses import dataclass

from playwright.sync_api import Locator, Page

from shopsmart.pages.base_page import BasePage


@dataclass(frozen=True)
class CartLine:
    """One product row as the cart (or the checkout review) displays it."""

    name: str
    price: str
    quantity: str
    total: str


#: The cart table and the checkout's order review share this row markup.
PRODUCT_ROWS = "tr[id^='product-']"
ROW_NAME = ".cart_description h4"
ROW_PRICE = ".cart_price"
ROW_QUANTITY = ".cart_quantity"
ROW_TOTAL = ".cart_total_price"


def read_lines(page: Page) -> list[CartLine]:
    """Every product row on the page, in display order."""
    lines = []
    for row in page.locator(PRODUCT_ROWS).all():
        lines.append(
            CartLine(
                name=row.locator(ROW_NAME).inner_text().strip(),
                price=row.locator(ROW_PRICE).inner_text().strip(),
                quantity=row.locator(ROW_QUANTITY).inner_text().strip(),
                total=row.locator(ROW_TOTAL).inner_text().strip(),
            )
        )
    return lines


class CartPage(BasePage):
    PATH = "/view_cart"

    CHECKOUT = ".check_out"
    LOGIN_PROMPT = "Register / Login account to proceed on checkout."

    @property
    def product_rows(self) -> Locator:
        return self.page.locator(PRODUCT_ROWS)

    def lines(self) -> list[CartLine]:
        """The cart's contents as displayed: name, price, quantity, line total."""
        return read_lines(self.page)

    def proceed_to_checkout(self):
        """Click Proceed To Checkout as a guest, which opens the login modal."""
        self.page.locator(self.CHECKOUT).click()
        # The prompt is a Bootstrap modal with a fade transition and no
        # network round-trip to wait on.
        self.page.wait_for_timeout(2000)
        return self

    def checkout(self):
        """Click Proceed To Checkout while logged in, landing on ``/checkout``."""
        from shopsmart.pages.checkout_page import CheckoutPage

        checkout = CheckoutPage(self.page, self.base_url)
        self.page.locator(self.CHECKOUT).click()
        self.page.wait_for_url(checkout.url)
        return checkout

    @property
    def login_required_prompt(self) -> Locator:
        """Modal shown when a guest tries to check out."""
        return self.page.get_by_text(self.LOGIN_PROMPT)
