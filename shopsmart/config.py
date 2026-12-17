"""Runtime configuration for the ShopSmart suite.

Every setting has a default that works on a clean clone with no setup, so
``pip install -r requirements.txt && pytest`` is the whole install story.

Two rules this module exists to enforce:

1. **Headless is the default.** A test run must not depend on a display
   server. Headed is an opt-in for a human who wants to watch.
2. **Nothing here reads a credential.** The suite registers the accounts it
   needs (see the ``registered_account`` fixture) and deletes them again, so
   there is no secret to supply and none to leak.

Resolution is a pure function of a mapping, which is what makes it testable
without touching ``os.environ``.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

BASE_URL = "https://www.automationexercise.com"

#: The browser engines the web suite runs on. Chromium is the default because
#: it is what the published recordings and the visual baselines were made
#: with; Firefox and WebKit are opt-in per run (BROWSER=firefox) and are run
#: side by side in the E2E workflow's browser matrix.
BROWSERS = ("chromium", "firefox", "webkit")
DEFAULT_BROWSER = "chromium"

#: Playwright device descriptor used by the mobile-web tests.
MOBILE_DEVICE = "iPhone 13"

#: Default simulator model for the native iOS test. Overridable, never a UDID —
#: UDIDs are machine-specific and are discovered at runtime instead.
DEFAULT_IOS_DEVICE_NAME = "iPhone 17"

TRUTHY = frozenset({"1", "true", "yes", "on"})
FALSEY = frozenset({"0", "false", "no", "off"})


def as_bool(value: str | None, default: bool) -> bool:
    """Interpret an environment-variable string as a boolean.

    Unset or unrecognised values fall back to ``default`` rather than raising,
    because a typo in a local shell should not fail a CI run in a way that
    looks like a product defect.
    """
    if value is None:
        return default
    normalised = value.strip().lower()
    if normalised in TRUTHY:
        return True
    if normalised in FALSEY:
        return False
    return default


@dataclass(frozen=True)
class Settings:
    """Resolved settings for one pytest session."""

    base_url: str = BASE_URL
    browser: str = DEFAULT_BROWSER
    headless: bool = True
    slow_mo: int = 0
    record_video: bool = True
    update_snapshots: bool = False
    mobile_device: str = MOBILE_DEVICE
    ios_device_name: str = DEFAULT_IOS_DEVICE_NAME
    ios_udid: str | None = None
    ios_bundle_id: str = "com.saucelabs.mydemo.app.ios"
    appium_server: str = "http://127.0.0.1:4723"

    def url(self, path: str = "") -> str:
        """Absolute URL for a site-relative path."""
        return f"{self.base_url}{path}"


def resolve_browser(value: str | None) -> str:
    """Validate a browser name. Unset means Chromium; a typo is an error.

    Unlike the boolean settings, an unknown browser does not fall back to the
    default: a run asked for Firefox that quietly ran Chromium would report a
    cross-browser pass that never happened.
    """
    if value is None or not value.strip():
        return DEFAULT_BROWSER
    name = value.strip().lower()
    if name not in BROWSERS:
        choices = ", ".join(BROWSERS)
        raise ValueError(f"Unknown browser {value!r}. Choose one of: {choices}.")
    return name


def load_settings(
    env: Mapping[str, str] | None = None,
    *,
    headed: bool = False,
    browser: str | None = None,
) -> Settings:
    """Build :class:`Settings` from an environment mapping and CLI flags.

    ``headed`` comes from ``pytest --headed`` and wins over the environment,
    because an explicit flag on the command line is a stronger signal of
    intent than an exported variable someone forgot about. ``browser`` comes
    from ``pytest --browser`` and wins over ``BROWSER`` for the same reason.
    """
    env = os.environ if env is None else env

    headed_requested = headed or as_bool(env.get("HEADED"), False)

    slow_mo_raw = env.get("SLOW_MO", "")
    try:
        slow_mo = max(0, int(slow_mo_raw))
    except ValueError:
        slow_mo = 0

    return Settings(
        base_url=env.get("SHOPSMART_BASE_URL") or BASE_URL,
        browser=resolve_browser(browser or env.get("BROWSER")),
        headless=not headed_requested,
        slow_mo=slow_mo,
        record_video=as_bool(env.get("RECORD_VIDEO"), True),
        update_snapshots=as_bool(env.get("UPDATE_SNAPSHOTS"), False),
        mobile_device=env.get("MOBILE_DEVICE") or MOBILE_DEVICE,
        ios_device_name=env.get("IOS_DEVICE_NAME") or DEFAULT_IOS_DEVICE_NAME,
        ios_udid=env.get("IOS_UDID") or None,
        ios_bundle_id=env.get("IOS_BUNDLE_ID") or Settings.ios_bundle_id,
        appium_server=env.get("APPIUM_SERVER") or Settings.appium_server,
    )
