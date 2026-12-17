# Test strategy

One page: what this suite tests, how, against what, and what it does not test.
The gates that enforce it are in [`quality-gates.md`](quality-gates.md).

## Scope

**System under test:** automationexercise.com, a public third-party practice
storefront. This repository does not own it, cannot deploy it, and cannot see
its defects being fixed.

**In scope**

| Area | How it is tested |
|---|---|
| Authentication | Valid login (desktop and emulated iPhone), unregistered user, empty form |
| Catalogue and search | Category page, matching search, no-match search, a data-driven table of search terms (whole word, partial, no match), API-to-UI agreement on a product |
| Cart and checkout | Add to cart, guest checkout gate, signed-in purchase funnel through to the mock payment confirmation |
| Contact form | Submission and success message |
| Visual | Product grid's first row against a committed baseline |
| Accessibility | axe-core WCAG 2.1 A/AA scan of the login page and product listing, as a regression guard |
| Native iOS | One Appium test against a *different* app (a public demo app), run locally only |
| The framework itself | Unit tests: settings, page-object boundary, credential hygiene, the published pages' numbers, comparison and accessibility rules |

The 54 manual test cases in `test-cases/` are the test *design*. Automation
covers a deliberately small, risk-chosen subset of them. The mapping, and
what is not automated, is published in `test-cases.html`.

## Approach

- **Page objects own every selector.** A unit test fails the build if a test
  file reaches past one.
- **Fresh state per test.** Each test gets its own browser context. Tests that
  need an account register a throwaway one and delete it at teardown. There
  are no shared credentials.
- **Assert the outcome, not the heading.** Where a page renders the same
  chrome either way (search results), the test counts results. Where two
  systems should agree (API and UI, listing and cart), the test takes a value
  from one and requires it from the other instead of hardcoding it.
- **Opt-in ad blocking.** Tests that cannot tolerate third-party ad churn
  (visual, accessibility, the long purchase funnel) block ad networks at the
  request level. The rest run with the site as a visitor sees it.
- **Two gates by what a result means.** Deterministic checks gate every
  change. The live suite is run on demand and reported, because it can fail
  for reasons outside this repository. See `quality-gates.md`.

## Risk assessment

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Practice site down or slow | Medium | Live run fails, nothing learned | Live suite is reported, not gated. Up to 2 retries in the on demand run only |
| Ad overlay intercepts a click | High | False failure | Direct navigation where possible. Request-level ad blocking where a test cannot tolerate it |
| Site markup changes | Medium | Tests break | Selectors live only in page objects, so one file changes |
| Catalogue data changes | Low | Visual and API tests fail | Intended: the catalogue is part of what those tests check. Products are chosen by rule, not hardcoded, wherever possible |
| Visual baseline platform drift | High on a new OS | False failure | Per-platform baselines. A missing baseline fails and saves a candidate. It is never auto-accepted |
| Site's accessibility gets worse | Low | Unnoticed regression | New critical/serious axe violations fail. Known ones are printed every run |
| A published number drifts from the code | Medium | Credibility | Unit tests derive and check every count in the README and published pages |

## Environments

| Environment | What runs | Notes |
|---|---|---|
| Developer machine (macOS) | Everything, including native iOS | A macOS visual baseline is committed here |
| GitHub Actions `ubuntu-latest`, every push and PR | Lint, format, unit tests, collection integrity | No browser binaries, no network to the site |
| GitHub Actions `ubuntu-24.04`, on demand | `pytest -m ui` against the live site, once per browser (Chromium, Firefox, WebKit) | Pinned because Playwright does not yet support the newer `ubuntu-latest` image. The Linux visual baseline is committed for Chromium only |
| Target | The public production practice site | There is no staging environment. `SHOPSMART_BASE_URL` can point the suite at another host |

The suite runs on Chromium, Firefox and WebKit, the three engines Playwright
ships. Chromium is the default locally (`BROWSER=firefox` or
`pytest --browser firefox` picks another); the on demand E2E run covers all
three. These are Playwright's builds of each engine, not branded Chrome, Firefox
or Safari, and WebKit on Linux is not Safari on a Mac.

Mobile web is Playwright's iPhone 13 device emulation, not a real mobile
browser. On Firefox it is weaker still: Firefox has no mobile mode, so
Playwright rejects `is_mobile` there and the fixture drops it. The viewport,
user agent, scale factor and touch still apply, so the Firefox mobile test is
a phone-sized Firefox, not a phone browser.

Visual baselines are per browser and per platform. Chromium has macOS and
Linux baselines; Firefox and WebKit have macOS baselines only. On the Linux E2E
job, the visual test therefore fails on Firefox and WebKit by design until
their Linux baselines are reviewed and committed. The candidate images are in
that run's artifact.

## Entry and exit criteria

**Entry, to run the live suite:** the deterministic gate is green on the
commit, the practice site responds, and the browser under test is installed
(`playwright install chromium`, or `firefox` or `webkit`).

**Exit, for a change to merge:** lint, format, unit tests and collection
integrity are green on Python 3.12 and 3.13. Any change to the web suite's
size updates the count in `ci.yml` in the same commit.

**Exit, for a live run to count as passing:** every `ui` test passes within
the allowed retries. A test that cannot pass is fixed or removed with a
reason. It is never skipped to get to green.

## Not covered

Stated plainly, because a strategy that implies coverage it does not have is
worse than a short one:

- **No performance or load testing.** Nothing here measures response times,
  throughput or behaviour under load. The suite's timeouts are a failure
  threshold, not a performance check.
- **No security testing.** No authentication-bypass, injection, session or
  dependency-vulnerability testing of the site. Credential hygiene checks
  apply to this repository's own source only.
- **No real-device or branded-browser testing.** The three engines are
  Playwright's builds, mobile is emulated, and Firefox mobile has no mobile
  mode (see Environments).
- **No accessibility compliance claim.** The axe scan is automated and
  partial. It covers two pages and only what axe can detect, and it accepts
  documented known violations. It does not replace a manual audit.
- **No API contract testing.** One endpoint is called, to feed one UI check.
- **No payment testing.** The checkout ends at the site's mock payment form.
- **Most of the 54 designed cases are not automated.** That is a choice, and
  the published page shows which ones are.
