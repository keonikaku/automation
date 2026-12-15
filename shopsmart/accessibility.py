"""Accessibility scanning with axe-core, and an honest way to assert on it.

axe-core (Deque's rules engine, bundled by ``axe-playwright-python``) is
injected into the page and run against the live DOM. The practice site is a
third party and does not pass WCAG 2.1 AA. A test that asserted "no
violations" would be red forever, and a test that asserted nothing would be
decoration. This module takes the middle path, and says what it is:

* **Scope.** Only rules tagged WCAG 2.0 / 2.1 level A and AA. axe's
  "best-practice" rules (landmarks, a single ``h1``, regions) are not WCAG
  failures and are left out.
* **Report everything in scope.** Every violation found, at every impact
  level, is printed to the test output with its node count and help URL.
* **Fail only on what is new.** Each scanned page has a documented list of
  known violations, recorded on 2026-12-14 against axe-core 4.14.1. A
  *critical* or *serious* violation that is not on that list fails the test.
  Moderate and minor findings are reported, not asserted.

That makes the test a regression guard, not a compliance claim: it says the
pages have not got worse than they were when the list was written. It says
nothing about whether they are accessible. They are not.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from playwright.sync_api import Page

#: axe tags for WCAG 2.0 and 2.1, levels A and AA.
WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]

#: Impact levels that fail the test when a violation is not already known.
BLOCKING_IMPACTS = frozenset({"critical", "serious"})

#: Known violations, by page and rule. A set names the exact elements that
#: are accepted; ``None`` accepts the rule wherever it occurs on that page.
#:
#: ``button-name`` (critical): the newsletter subscribe button in the footer
#: (``#subscribe``) and the search button (``#submit_search``) are icon-only
#: buttons with no accessible name. Accepted on those two elements only — a
#: new unnamed button anywhere else still fails.
#:
#: ``color-contrast`` (serious): the orange-on-white prices and the active
#: header link. On the login page only the header link fails, so it is pinned
#: to that element. On the product listing it is accepted rule-wide because
#: the offending elements are every product price on the listing, and
#: their selectors are positional (``nth-child``) — pinning them would make
#: the test fail whenever the catalogue changed, which is not an
#: accessibility regression.
KnownViolations = Mapping[str, frozenset[str] | None]

KNOWN_VIOLATIONS: dict[str, KnownViolations] = {
    "login": {
        "button-name": frozenset({"#subscribe"}),
        "color-contrast": frozenset({'a[href$="login"]'}),
    },
    "products": {
        "button-name": frozenset({"#subscribe", "#submit_search"}),
        "color-contrast": None,
    },
}


@dataclass(frozen=True)
class Violation:
    """One axe rule that failed, and the elements it failed on."""

    rule: str
    impact: str
    help: str
    help_url: str
    targets: tuple[str, ...]


def parse_violations(response: Mapping) -> list[Violation]:
    """Turn axe's raw result object into :class:`Violation` records."""
    violations = []
    for item in response.get("violations", []):
        targets = tuple(
            # A target is a list of selectors, one per nested frame/shadow root.
            " >> ".join(node.get("target", []))
            for node in item.get("nodes", [])
        )
        violations.append(
            Violation(
                rule=item["id"],
                impact=item.get("impact") or "unknown",
                help=item.get("help", ""),
                help_url=item.get("helpUrl", ""),
                targets=targets,
            )
        )
    return violations


def scan(page: Page, tags: list[str] = WCAG_TAGS) -> list[Violation]:
    """Run axe-core against ``page``, restricted to ``tags``."""
    from axe_playwright_python.sync_playwright import Axe

    options = {"runOnly": {"type": "tag", "values": tags}, "resultTypes": ["violations"]}
    return parse_violations(Axe().run(page, options=options).response)


def unexpected(
    violations: list[Violation],
    known: KnownViolations,
    impacts: frozenset[str] = BLOCKING_IMPACTS,
) -> list[tuple[Violation, tuple[str, ...]]]:
    """Blocking violations not covered by ``known``, with the uncovered targets."""
    found = []
    for violation in violations:
        if violation.impact not in impacts:
            continue
        if violation.rule in known and known[violation.rule] is None:
            continue
        accepted = known.get(violation.rule) or frozenset()
        uncovered = tuple(t for t in violation.targets if t not in accepted)
        if uncovered:
            found.append((violation, uncovered))
    return found


def resolved(violations: list[Violation], known: KnownViolations) -> list[str]:
    """Known rules that no longer occur — the list can be tightened."""
    present = {violation.rule for violation in violations}
    return sorted(rule for rule in known if rule not in present)


def report(page_name: str, violations: list[Violation]) -> str:
    """A plain-text summary of every violation found, for the test output."""
    if not violations:
        return f"axe: {page_name}: no WCAG A/AA violations"
    lines = [f"axe: {page_name}: {len(violations)} WCAG A/AA rule(s) violated"]
    for violation in sorted(violations, key=lambda v: (v.impact, v.rule)):
        lines.append(
            f"  [{violation.impact}] {violation.rule}: {len(violation.targets)} "
            f"element(s) — {violation.help} ({violation.help_url})"
        )
        for target in violation.targets[:5]:
            lines.append(f"      {target}")
        if len(violation.targets) > 5:
            lines.append(f"      … and {len(violation.targets) - 5} more")
    return "\n".join(lines)
