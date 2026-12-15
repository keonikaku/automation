"""Keep the practice site's third-party ads out of tests that cannot tolerate them.

automationexercise.com serves Google ad units: a sticky banner over the bottom
of the viewport, ad slots inside the page, and a full-screen "vignette" that
can intercept a navigation click (it did exactly that to the checkout button
while the purchase-funnel test was being written). None of it is the site
under test, and all of it changes from one load to the next.

Most tests in this suite live with the ads. The tests that cannot — a pixel
comparison, an accessibility scan meant to describe the first-party page, and
a long multi-page journey — block the ad networks at the request level, so the
ad code never loads at all. Blocking is explicit and opt-in, so it is always
visible in the test which pages were measured without ads.
"""

from __future__ import annotations

import re

from playwright.sync_api import BrowserContext, Route

#: Hosts that serve ads or ad-consent tooling to the practice site. Matched
#: against the request URL's host, not the whole URL, so a first-party path
#: that happens to contain one of these words is never blocked.
AD_HOSTS = re.compile(
    r"(^|\.)("
    r"googlesyndication\.com"
    r"|doubleclick\.net"
    r"|googleadservices\.com"
    r"|adservice\.google\.com"
    r"|adtrafficquality\.google"
    r"|fundingchoicesmessages\.google\.com"
    r")$"
)

_HOST = re.compile(r"^[a-z][a-z0-9+.-]*://([^/:?#]+)", re.IGNORECASE)


def is_ad_request(url: str) -> bool:
    """True if ``url`` is served by one of :data:`AD_HOSTS`."""
    match = _HOST.match(url)
    return bool(match and AD_HOSTS.search(match.group(1).lower()))


def _route(route: Route) -> None:
    if is_ad_request(route.request.url):
        route.abort()
    else:
        route.continue_()


def block_ads(context: BrowserContext) -> BrowserContext:
    """Abort every ad-network request made by any page in ``context``."""
    context.route("**/*", _route)
    return context
