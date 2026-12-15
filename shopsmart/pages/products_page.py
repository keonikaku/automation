"""Product listing, search results, and category pages."""

from __future__ import annotations

import re

from playwright.sync_api import Locator

from shopsmart.config import BASE_URL
from shopsmart.pages.base_page import BasePage


class ProductsPage(BasePage):
    PATH = "/products"

    SEARCH_INPUT = "#search_product"
    SEARCH_SUBMIT = "#submit_search"
    RESULTS_HEADING = "Searched Products"

    #: One card per matching product inside the results grid. Counting these is
    #: how the suite tells "results returned" from "no results" — the heading
    #: renders either way, so asserting on the heading alone proves nothing.
    RESULT_CARDS = ".features_items .product-image-wrapper"

    #: Inside a card. ``.productinfo`` is the visible face; ``.product-overlay``
    #: repeats the same text for the hover state and is deliberately not used.
    CARD_NAME = ".productinfo p"
    CARD_PRICE = ".productinfo h2"

    #: The "All Products" heading above the grid, and how many cards make up
    #: the first row at a desktop viewport.
    GRID_HEADING = ".features_items h2.title"
    FIRST_ROW_CARDS = 3

    #: Ad slots and iframes. Masked in screenshots as a second line of defence
    #: behind request-level ad blocking (``shopsmart.ads``).
    AD_SLOTS = "ins.adsbygoogle, iframe"

    ADD_TO_CART = ".add-to-cart"
    VIEW_CART = "View Cart"
    CART_MODAL = "#cartModal"
    MODAL_VIEW_CART = "#cartModal a[href='/view_cart']"

    def search(self, term: str):
        self.page.fill(self.SEARCH_INPUT, term)
        self.page.click(self.SEARCH_SUBMIT)
        self.page.wait_for_load_state("domcontentloaded")
        return self

    @property
    def results_heading(self) -> Locator:
        return self.page.get_by_text(self.RESULTS_HEADING)

    @property
    def result_cards(self) -> Locator:
        return self.page.locator(self.RESULT_CARDS)

    def result_count(self) -> int:
        """How many product cards the results grid is showing."""
        return self.result_cards.count()

    def result_names(self) -> list[str]:
        """The product name on every result card, in page order."""
        return [
            name.strip()
            for name in self.result_cards.locator(self.CARD_NAME).all_inner_texts()
        ]

    def result_card(self, name: str) -> Locator:
        """The result card whose product name is exactly ``name``.

        Exact, not substring: searching "Top" returns "Blue Top" and "Winter
        Top", and a substring match would let either one satisfy a check meant
        for the other.
        """
        exact = re.compile(rf"^\s*{re.escape(name)}\s*$")
        return self.result_cards.filter(
            has=self.page.locator(self.CARD_NAME, has_text=exact)
        )

    def result_price(self, name: str) -> Locator:
        """The price shown on the result card for ``name``."""
        return self.result_card(name).locator(self.CARD_PRICE)

    def first_row_screenshot(self) -> bytes:
        """PNG of the grid heading and the first row of product cards.

        Waits for web fonts and for the row's images to finish decoding, so the
        capture does not race the page. The clip is computed in document
        coordinates, which is what ``full_page=True`` clips against.
        """
        cards = self.page.locator(self.RESULT_CARDS)
        cards.nth(self.FIRST_ROW_CARDS - 1).wait_for()
        self.page.wait_for_function("() => document.fonts.status === 'loaded'")
        self.page.wait_for_function(
            """([selector, n]) => [...document.querySelectorAll(selector)]
                .slice(0, n)
                .every(card => [...card.querySelectorAll('img')]
                    .every(img => img.complete && img.naturalWidth > 0))""",
            arg=[self.RESULT_CARDS, self.FIRST_ROW_CARDS],
        )
        clip = self.page.evaluate(
            """([heading, selector, n]) => {
                const boxes = [document.querySelector(heading),
                               ...[...document.querySelectorAll(selector)].slice(0, n)]
                    .map(el => el.getBoundingClientRect());
                const left = Math.min(...boxes.map(b => b.left)) + window.scrollX;
                const top = Math.min(...boxes.map(b => b.top)) + window.scrollY;
                const right = Math.max(...boxes.map(b => b.right)) + window.scrollX;
                const bottom = Math.max(...boxes.map(b => b.bottom)) + window.scrollY;
                return {x: left, y: top, width: right - left, height: bottom - top};
            }""",
            [self.GRID_HEADING, self.RESULT_CARDS, self.FIRST_ROW_CARDS],
        )
        return self.page.screenshot(
            clip=clip,
            full_page=True,
            animations="disabled",
            caret="hide",
            scale="css",
            mask=[self.page.locator(self.AD_SLOTS)],
        )

    def add_to_cart(self, name: str):
        """Add the result card named ``name``, then follow the modal into the cart.

        Waits on the modal itself rather than a fixed delay, and clicks the
        modal's own View Cart link, so a stray "View Cart" elsewhere on the
        page cannot be the one clicked.
        """
        self.result_card(name).locator(f".productinfo {self.ADD_TO_CART}").click()
        self.page.locator(self.CART_MODAL).wait_for(state="visible")
        self.page.locator(self.MODAL_VIEW_CART).click()
        self.page.wait_for_load_state("domcontentloaded")
        from shopsmart.pages.cart_page import CartPage

        return CartPage(self.page, self.base_url)

    def add_first_product_to_cart(self):
        """Add the first listed product, then follow the modal into the cart."""
        self.page.locator(self.ADD_TO_CART).first.click()
        # The confirmation modal animates in; it has no stable ready-state hook.
        self.page.wait_for_timeout(2000)
        self.page.get_by_text(self.VIEW_CART).click()
        self.page.wait_for_load_state("domcontentloaded")
        from shopsmart.pages.cart_page import CartPage

        return CartPage(self.page, self.base_url)


class CategoryPage(BasePage):
    """A category listing, e.g. Women > Dress.

    Navigated to directly rather than through the sidebar: the practice site
    serves interstitial ads over the category links, and clicking through them
    was testing the ad network rather than the site.
    """

    #: Women > Dress on the practice site.
    WOMEN_DRESS_ID = 1
    WOMEN_DRESS_HEADING = "Women - Dress Products"

    def __init__(self, page, base_url: str = BASE_URL, category_id: int = WOMEN_DRESS_ID):
        super().__init__(page, base_url)
        self.category_id = category_id

    @property
    def url(self) -> str:
        return f"{self.base_url}/category_products/{self.category_id}"

    @property
    def heading(self) -> Locator:
        return self.page.get_by_text(self.WOMEN_DRESS_HEADING)
