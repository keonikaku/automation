"""Shared page-object behaviour.

Every page object owns its own selectors. Tests call methods and read
properties; no test file contains a raw selector string. That boundary is the
whole point — when the practice site moves an element, exactly one file
changes.

The site header (login state, logout, delete account) is present on every
page, so it lives here rather than in a component nobody would remember to
instantiate.
"""

from __future__ import annotations

from playwright.sync_api import Locator, Page

from shopsmart.config import BASE_URL

#: Heading of the bare page the practice site serves in place of the real one
#: when its request queue is full. It carries none of the site's markup, so a
#: test that lands on it waits the full timeout for a field that is not there.
OVERLOAD_TEXT = "This website is under heavy load"


class SiteOverloadedError(RuntimeError):
    """The practice site kept answering with its 'queue full' page."""


class BasePage:
    """A page on the practice site."""

    #: Site-relative path this page is reachable at. ``""`` means the home page.
    PATH: str = ""

    #: How many extra navigations :meth:`open` makes when the site answers with
    #: its overload page, and how long it pauses before each one.
    OVERLOAD_RETRIES = 3
    OVERLOAD_BACKOFF_MS = 3000

    def __init__(self, page: Page, base_url: str = BASE_URL) -> None:
        self.page = page
        self.base_url = base_url

    # ── navigation ────────────────────────────────────────────────────
    @property
    def url(self) -> str:
        """The absolute URL this page object navigates to."""
        return f"{self.base_url}{self.PATH}"

    def open(self):
        """Navigate to this page and wait for the DOM to be ready.

        The live site sometimes answers with a 'queue full' page instead of
        the one asked for. Waiting longer does not help, so navigate again
        after a pause, and fail with a message that names the real cause
        rather than a timeout on whatever field the test reaches for next.
        """
        for attempt in range(self.OVERLOAD_RETRIES + 1):
            if attempt:
                self.page.wait_for_timeout(self.OVERLOAD_BACKOFF_MS)
            self.page.goto(self.url)
            self.page.wait_for_load_state("domcontentloaded")
            if not self.site_overloaded():
                return self
        raise SiteOverloadedError(
            f"{self.url} answered with the site's overload page "
            f"{self.OVERLOAD_RETRIES + 1} times in a row."
        )

    def site_overloaded(self) -> bool:
        """True if the page showing is the site's 'queue full' page."""
        return self.page.get_by_text(OVERLOAD_TEXT).count() > 0

    @property
    def current_url(self) -> str:
        return self.page.url

    # ── header, present on every page ─────────────────────────────────
    @property
    def logged_in_banner(self) -> Locator:
        """The header's 'Logged in as <name>' link."""
        return self.page.locator("a:has-text('Logged in as')")

    def is_logged_in(self) -> bool:
        return self.logged_in_banner.count() > 0

    def logout(self):
        self.page.click("a[href='/logout']")
        self.page.wait_for_load_state("domcontentloaded")
        return self

    def delete_account(self):
        """Delete the currently logged-in account and confirm the site said so."""
        self.page.click("a[href='/delete_account']")
        self.page.wait_for_load_state("domcontentloaded")
        return self

    @property
    def account_deleted_confirmation(self) -> Locator:
        return self.page.locator("[data-qa='account-deleted']")
