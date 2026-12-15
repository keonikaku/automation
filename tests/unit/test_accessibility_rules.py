"""The accessibility assertion's rules — no browser, no axe run."""

from __future__ import annotations

from shopsmart.accessibility import (
    KNOWN_VIOLATIONS,
    WCAG_TAGS,
    Violation,
    parse_violations,
    report,
    resolved,
    unexpected,
)


def violation(rule, impact, *targets):
    return Violation(rule, impact, "help", "https://example.test", tuple(targets))


AXE_RESPONSE = {
    "violations": [
        {
            "id": "button-name",
            "impact": "critical",
            "help": "Buttons must have discernible text",
            "helpUrl": "https://example.test/button-name",
            "nodes": [{"target": ["#subscribe"]}, {"target": ["iframe", "#inner"]}],
        },
        {"id": "region", "impact": None, "nodes": []},
    ]
}


def test_axe_results_are_parsed_with_frame_aware_targets():
    parsed = parse_violations(AXE_RESPONSE)
    assert parsed[0].rule == "button-name"
    assert parsed[0].targets == ("#subscribe", "iframe >> #inner")
    assert parsed[1].impact == "unknown"


def test_a_known_violation_on_a_known_element_does_not_fail():
    known = {"button-name": frozenset({"#subscribe"})}
    assert unexpected([violation("button-name", "critical", "#subscribe")], known) == []


def test_a_known_rule_on_a_new_element_still_fails():
    """Accepting #subscribe must not accept every unnamed button on the page."""
    known = {"button-name": frozenset({"#subscribe"})}
    found = unexpected([violation("button-name", "critical", "#subscribe", "#new")], known)
    assert [targets for _, targets in found] == [("#new",)]


def test_a_rule_accepted_page_wide_does_not_fail_anywhere():
    known = {"color-contrast": None}
    assert unexpected([violation("color-contrast", "serious", "a", "b", "c")], known) == []


def test_a_new_serious_rule_fails():
    found = unexpected([violation("image-alt", "serious", "img")], {})
    assert [v.rule for v, _ in found] == ["image-alt"]


def test_moderate_and_minor_findings_are_reported_not_asserted():
    findings = [violation("list", "moderate", "ul"), violation("x", "minor", "p")]
    assert unexpected(findings, {}) == []
    assert "[moderate] list" in report("login", findings)


def test_a_fixed_known_violation_is_noticed():
    known = {"button-name": frozenset({"#subscribe"}), "color-contrast": None}
    assert resolved([violation("color-contrast", "serious", "a")], known) == ["button-name"]


def test_an_empty_scan_reports_as_clean():
    assert report("products", []) == "axe: products: no WCAG A/AA violations"


def test_the_scan_is_scoped_to_wcag_a_and_aa_only():
    """Best-practice rules are not WCAG failures and must not be asserted on."""
    assert WCAG_TAGS == ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]


def test_every_scanned_page_has_a_documented_known_list():
    assert set(KNOWN_VIOLATIONS) == {"login", "products"}
