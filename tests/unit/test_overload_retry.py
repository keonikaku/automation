"""BasePage.open() retries when the live site serves its 'queue full' page.

The practice site intermittently answers a navigation with a bare overload
page that has none of its markup. Before this guard, the next fill or click
waited out the full timeout and reported a missing field. A fake page stands
in for Playwright here, so no browser or network is involved.
"""

from __future__ import annotations

import pytest

from shopsmart.pages import LoginPage
from shopsmart.pages.base_page import OVERLOAD_TEXT, SiteOverloadedError


class _Text:
    def __init__(self, present: bool) -> None:
        self._present = present

    def count(self) -> int:
        return 1 if self._present else 0


class FakePage:
    """Serves the overload page for the first ``overloaded`` navigations."""

    def __init__(self, overloaded: int) -> None:
        self.overloaded = overloaded
        self.gotos: list[str] = []
        self.pauses: list[int] = []

    def goto(self, url: str) -> None:
        self.gotos.append(url)

    def wait_for_load_state(self, state: str) -> None:
        pass

    def wait_for_timeout(self, ms: int) -> None:
        self.pauses.append(ms)

    def get_by_text(self, text: str) -> _Text:
        assert text == OVERLOAD_TEXT
        return _Text(len(self.gotos) <= self.overloaded)


def test_open_navigates_once_when_the_site_is_healthy():
    page = FakePage(overloaded=0)
    LoginPage(page).open()
    assert len(page.gotos) == 1
    assert page.pauses == []


def test_open_retries_through_a_transient_overload():
    page = FakePage(overloaded=2)
    LoginPage(page).open()
    assert len(page.gotos) == 3
    assert page.pauses == [LoginPage.OVERLOAD_BACKOFF_MS] * 2


def test_open_names_the_overload_when_it_does_not_clear():
    page = FakePage(overloaded=99)
    with pytest.raises(SiteOverloadedError, match="overload page"):
        LoginPage(page).open()
    assert len(page.gotos) == LoginPage.OVERLOAD_RETRIES + 1
