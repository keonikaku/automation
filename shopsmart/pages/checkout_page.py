"""Checkout review (``/checkout``) and payment (``/payment``)."""

from __future__ import annotations

from dataclasses import dataclass

from playwright.sync_api import Locator

from shopsmart.pages.base_page import BasePage
from shopsmart.pages.cart_page import CartLine, read_lines


@dataclass(frozen=True)
class CardDetails:
    """Synthetic card details for the practice site's mock payment form.

    The site processes no payment. 4111 1111 1111 1111 is the industry's
    published test card number and is not a real account.
    """

    name_on_card: str = "Test Account"
    number: str = "4111111111111111"
    cvc: str = "123"
    expiry_month: str = "12"
    expiry_year: str = "2030"


class CheckoutPage(BasePage):
    """Address details and order review, shown to a logged-in user."""

    PATH = "/checkout"

    DELIVERY_ADDRESS = "#address_delivery"
    TOTAL_AMOUNT = "tr:has-text('Total Amount') .cart_total_price"
    PLACE_ORDER = "a.check_out"

    @property
    def delivery_address(self) -> Locator:
        return self.page.locator(self.DELIVERY_ADDRESS)

    def lines(self) -> list[CartLine]:
        """The order review's product rows."""
        return read_lines(self.page)

    @property
    def total_amount(self) -> Locator:
        return self.page.locator(self.TOTAL_AMOUNT)

    def place_order(self):
        payment = PaymentPage(self.page, self.base_url)
        self.page.locator(self.PLACE_ORDER).click()
        self.page.wait_for_url(payment.url)
        return payment


class PaymentPage(BasePage):
    PATH = "/payment"

    NAME_ON_CARD = "[data-qa='name-on-card']"
    CARD_NUMBER = "[data-qa='card-number']"
    CVC = "[data-qa='cvc']"
    EXPIRY_MONTH = "[data-qa='expiry-month']"
    EXPIRY_YEAR = "[data-qa='expiry-year']"
    PAY = "[data-qa='pay-button']"
    ORDER_PLACED = "[data-qa='order-placed']"

    def pay(self, card: CardDetails):
        self.page.fill(self.NAME_ON_CARD, card.name_on_card)
        self.page.fill(self.CARD_NUMBER, card.number)
        self.page.fill(self.CVC, card.cvc)
        self.page.fill(self.EXPIRY_MONTH, card.expiry_month)
        self.page.fill(self.EXPIRY_YEAR, card.expiry_year)
        self.page.click(self.PAY)
        self.page.wait_for_load_state("domcontentloaded")
        return self

    @property
    def order_placed_confirmation(self) -> Locator:
        return self.page.locator(self.ORDER_PLACED)
