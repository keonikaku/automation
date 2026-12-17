# ShopSmart QA Automation Suite

[![CI](https://github.com/keonikaku/automation/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/keonikaku/automation/actions/workflows/ci.yml)
[![E2E (on demand)](https://github.com/keonikaku/automation/actions/workflows/e2e-scheduled.yml/badge.svg)](https://github.com/keonikaku/automation/actions/workflows/e2e-scheduled.yml)

Playwright + pytest automation covering desktop web, mobile web, and native iOS
against a public practice e-commerce site.

**Two badges, deliberately.** `CI` is the deterministic gate — lint, unit tests,
and collection integrity, on every commit, dependent on nothing but this
repository. `E2E (on demand)` drives the live third-party practice site when
it is asked to; it can go amber for reasons no commit here controls, so it
reports rather than gates. Only the first is published on the portfolio site. The reasoning is in
[`docs/quality-gates.md`](docs/quality-gates.md).

![Playwright driving the practice store in Chromium: a product is added to the cart, the "Added!" confirmation appears, the shopping cart page lists Blue Top at Rs. 500, and the run continues to further pages and a second add-to-cart](docs/img/web-walkthrough-cart.gif)

*A 7-second excerpt at real speed, trimmed and converted to GIF but otherwise unedited, from the 2026-07-28 recording of the web suite running against the public practice site. The full recording is on the [walkthrough page](https://keonikaku.github.io/automation/).*

## Quick start

```bash
git clone https://github.com/keonikaku/automation.git
cd automation
pip install -r requirements.txt
playwright install chromium
pytest
```

That is the whole setup. No account to create, no credentials to supply, no
`.env` to fill in — the suite registers the accounts it needs and deletes them
again. `pytest` runs the unit suite and the 15 web tests (18 collected, because the
accessibility test runs once per page and the search table runs once per term); the native iOS test is
deselected by default because it needs macOS and a running Appium server.

**Watch it run:**

```bash
pytest --headed          # or: HEADED=1 pytest
pytest --headed -m ui    # just the browser tests
SLOW_MO=250 pytest --headed -m ui
```

**Another browser:** Chromium is the default. Firefox and WebKit run the same
suite:

```bash
playwright install firefox webkit
pytest -m ui --browser firefox    # or: BROWSER=webkit pytest -m ui
```

Headless is the default so the suite runs unattended.

## What runs where

| | Command | Needs |
|---|---|---|
| Deterministic checks | `pytest -m unit` | nothing but Python |
| Web suite (desktop + mobile) | `pytest -m ui` | Chromium (or `--browser firefox` / `webkit`), network |
| Native iOS | `pytest -m native` | macOS, Xcode, a booted Simulator, `appium` running |
| Everything except native | `pytest` | Chromium, network |

## Test coverage

Scope, approach, risks, environments, entry and exit criteria, and what is
**not** covered (no performance or security testing; three browser engines, not real devices) are in
[`docs/test-strategy.md`](docs/test-strategy.md).


Web suite — `tests/ui/`:

| Test | Type | Description |
|------|------|-------------|
| test_01_login | Happy path | Valid credentials — successful login |
| test_02_search | Happy path | Search returns matching products |
| test_03_filter_by_category | Happy path | Women › Dress category page |
| test_04_add_to_cart | Happy path | Add product to cart — cart page loads |
| test_05_checkout_requires_login | Negative | Guest checkout is blocked |
| test_06_contact_form | Happy path | Contact form success message |
| test_07_mobile_login | Mobile web | iPhone 13 emulation — login flow |
| test_08_invalid_login | Negative | Unregistered account is rejected |
| test_09_empty_login_fields | Negative | Empty form does not submit |
| test_10_search_no_results | Negative | Non-matching term returns nothing |
| test_12_api_product_is_searchable_in_ui | API + UI | A product from `GET /api/productsList` is found by UI search, at the API's price |
| test_13_products_first_row_matches_baseline | Visual | Product grid's first row matches the committed baseline (ads blocked, scoped to the grid) |
| test_14_purchase_funnel | End to end | Log in, search, add to cart, verify cart line and price, check out, pay (mock form) |
| test_15_no_new_serious_accessibility_violations | Accessibility | axe-core WCAG 2.1 A/AA scan of login and product listing. Reports all violations and fails on new critical/serious ones |
| test_16_search_terms_return_the_expected_results | Data-driven | One parametrized test over a table of search terms (matching, partial, no match), asserting result counts and names |

Native — `tests/native/`:

| Test | Type | Description |
|------|------|-------------|
| test_11_ios_native | Native iOS | Appium XCUITest — footer navigation, Sauce Labs demo app |

Framework — `tests/unit/`: settings resolution, simulator-selection rules, and
static contracts on the repository itself. These are the tests that gate every
commit. See [`docs/quality-gates.md`](docs/quality-gates.md) for what each one
covers and why.

## How it is put together

```
automation/
├── .github/workflows/
│   ├── ci.yml                  # deterministic gate — every push and PR
│   └── e2e-scheduled.yml       # live web suite, on demand, reported not gated
├── shopsmart/
│   ├── accessibility.py        # axe-core scan, report, known-violation rules
│   ├── ads.py                  # request-level ad blocking, opt-in per test
│   ├── api.py                  # product API client (Playwright request context)
│   ├── config.py               # settings resolution (headless default, base URL)
│   ├── ios.py                  # Simulator discovery — no hardcoded UDIDs
│   ├── visual.py               # screenshot comparison against committed baselines
│   └── pages/                  # page objects; the only place selectors live
├── tests/
│   ├── conftest.py             # browser, context, page and account fixtures
│   ├── unit/                   # deterministic — no network, no browser
│   ├── ui/                     # Playwright web tests
│   │   └── snapshots/          # visual baselines, one per platform
│   └── native/                 # Appium iOS
├── conftest.py                 # CLI options and location-based markers
├── pytest.ini                  # markers, default deselection, strict config
├── requirements.txt            # runtime deps, pinned
├── requirements-dev.txt        # + lint and retry plugin, pinned
├── build_test_cases_page.py    # regenerates test-cases.html + the combined CSV
├── test-cases/                 # the published manual test cases
│   ├── *_FINAL.csv                 # the four originals, unmodified
│   ├── 05_smoke_additional.csv     # smoke cases added after the exercise
│   └── all_test_cases_combined.csv # generated: all 54 with a Suite column
├── test-cases.html             # generated: all 54 cases + additions, rendered
├── demo/                       # recording runners — NOT tests, never collected
│   ├── record_web_walkthrough.py   # the whole web flow in one browser session
│   └── record_ios_walkthrough.py   # simctl capture while Appium drives the app
├── docs/quality-gates.md       # what must be green before a change lands, and why
├── docs/test-strategy.md       # scope, risks, environments, entry/exit, not covered
├── index.html                  # walkthrough page — the published recordings
└── recordings/                 # raw run output (gitignored)
    └── published/              # curated recordings backing the page (tracked)
```

**Page objects.** Tests describe intent; page objects own selectors. There is a
unit test that fails the build if a raw selector appears in a test file.

**Fixtures, not monkeypatching.** An earlier version of this suite patched
`Browser.new_page`, `Browser.new_context` and `Browser.close` at runtime to bolt
video recording onto tests that managed their own browsers. Nothing is patched
now. `tests/conftest.py` owns the browser lifecycle, and because a fixture
closes each context before the test finishes, Playwright flushes video to disk
on its own — which is the only thing the patch was buying.

**Self-registering accounts.** The `registered_account` fixture creates a
throwaway account on the practice site, hands the credentials to the test, and
deletes the account at teardown. Registration happens in a separate browser
context, so the test still has to log in for real. There are no credentials in
this repository and none to configure.

The one deliberate exception is `test_08_invalid_login`, which hardcodes a fake
unregistered address. Authenticating badly is the entire point of that test, so
it must not depend on an account existing — or on the environment deciding which
scenario it runs.

**The manual test cases are published too.** `test-cases/` holds 54 functional
test cases written before and alongside the automation, in their original CSV
form and unmodified. 19 of them carry `PENDING PM CLARIFICATION` instead of an
expected result — where the spec was silent, the case says so and proposes an
expectation rather than inventing one. One defect, SMART-201, is traced through
three catalog cases and is the whole original smoke suite. Five smoke cases
added after the exercise live in `05_smoke_additional.csv`; they render in their
own section of the page and are not counted in these numbers.

`Automated` is a **derived** column: it exists only in the generated outputs and
maps each case to the test in `tests/ui/` that covers it — 5 fully, 4 partially,
45 not automated. Unit tests fail the build if a named test stops existing, if a
mapped case title is not in the CSVs, if the generated page and the data
disagree, if an original CSV changes, or if the numbers in this paragraph drift
from the derived counts. Regenerate with `python build_test_cases_page.py`.

**Recording is a separate program from testing.** Each test in `tests/ui/` gets
a fresh browser context, because isolation is what makes a test mean anything.
That produces one short clip per test of a browser starting up, which shows nothing. So
`demo/` holds runners that drive the *same page objects* through one continuous
session for the camera. The suite was not loosened to get a better video; a
second caller of the same framework was added. Run them with
`python demo/record_web_walkthrough.py`.

**Simulator discovery.** The native iOS test used to carry a hardcoded UDID,
which meant it ran on exactly one Mac. `shopsmart/ios.py` now discovers a
simulator at runtime — preferring one that is already booted, then the model
named by `IOS_DEVICE_NAME`, then any available iPhone — and the selection rules
are unit-tested on Linux because parsing is split from the `xcrun` call.

## Configuration

Everything is optional; every default works on a clean clone.

| Variable | Default | Effect |
|---|---|---|
| `HEADED` | unset | `1` shows the browser window (same as `--headed`) |
| `BROWSER` | `chromium` | `firefox` or `webkit` runs the web suite on that engine (same as `--browser`). Anything else is an error |
| `SLOW_MO` | `0` | milliseconds of delay between actions, for watching a run |
| `RECORD_VIDEO` | `1` | `0` disables video recording |
| `SHOPSMART_BASE_URL` | the practice site | point the suite at another host |
| `UPDATE_SNAPSHOTS` | unset | `1` rewrites visual baselines instead of comparing against them |
| `MOBILE_DEVICE` | `iPhone 13` | Playwright device descriptor for mobile tests |
| `IOS_DEVICE_NAME` | `iPhone 17` | preferred Simulator model |
| `IOS_UDID` | unset | pin a specific Simulator, skipping discovery |
| `APPIUM_SERVER` | `http://127.0.0.1:4723` | Appium endpoint |

## Accessibility

`test_15_no_new_serious_accessibility_violations` injects axe-core (bundled
by `axe-playwright-python`) into the login page and the product listing and
runs only the WCAG 2.0/2.1 level A and AA rules.

The practice site does **not** meet WCAG 2.1 AA. Asserting zero violations
would fail on every run, and asserting nothing would make the scan
decoration. So the test prints every violation it finds, at every impact
level, and fails only when a critical or serious violation appears that is not
on the documented known list in `shopsmart/accessibility.py`. That list was
recorded on 2026-12-14 against axe-core 4.14.1. It is a regression guard, not
a compliance claim, and it is not a substitute for a manual accessibility
review.

## Visual regression

`test_13_products_first_row_matches_baseline` compares a screenshot of the
product grid's heading and first row of cards against a PNG committed in
`tests/ui/snapshots/`. Python Playwright has no `to_have_screenshot()` (that
lives only in the Node.js test runner), so `shopsmart/visual.py` does the
comparison with Pillow: a per-channel noise threshold, then a tight cap on the
fraction of pixels allowed to differ.

- **Scoped, not full page.** A full-page capture of the practice site is mostly
  third-party ads. The test blocks the ad networks at the request level
  (`shopsmart/ads.py`) and captures only the grid.
- **One baseline per browser and platform.** Fonts rasterise differently on
  macOS and Linux, and in each engine, so baselines are named
  `<name>-<browser>-<platform>.png`. Chromium has macOS and Linux baselines.
  Firefox and WebKit have **macOS only**. On Linux, including their on demand
  E2E jobs, the test fails by design until a Linux baseline is committed. It
  never writes its own baseline and passes. The candidate image is saved to
  `recordings/visual/` and uploaded with the run's artifacts, so that run
  produces the file to review and commit.
- **Updating.** `UPDATE_SNAPSHOTS=1 pytest -m ui -k test_13` rewrites the
  baseline for the current browser and platform (add `--browser firefox` or
  `webkit` for those engines). Review the image before committing it.

## Screen recording

Every web test records itself. The context fixture configures Playwright's
built-in video recording and closes the context at teardown, which is what
flushes the file; recordings land in `recordings/` as
`<test_name>_<timestamp>.webm`. **Failing tests are recorded the same way
passing ones are** — which is usually when you most want the video.

Recording works headless, which is what makes the CI run able to upload video
artifacts.

### What gets committed

Raw run output is **not** committed: `recordings/*.webm` and `recordings/*.mp4`
are gitignored, and those patterns are deliberately non-recursive so a stray run
can't sweep itself into the repo. Recordings chosen for publication are moved by
hand into **`recordings/published/`**, which *is* tracked — so publishing a
recording is always a deliberate act rather than a side effect of running the
suite.

The two files there back the
[walkthrough page](https://keonikaku.github.io/automation/): one continuous
recording of the web suite's flows in a single browser session, and one screen
capture of an iPhone Simulator while Appium drives the native app. Both are
unedited, both were recorded on 2026-07-28, and both were produced by the
runners in `demo/`.

## Test report

```bash
pytest -m ui --html=report.html --self-contained-html
```

`report.html` is generated output and is not committed. The on demand CI run
produces one on every execution and uploads it as a build artifact.

## Tools

Python 3.12–3.14 · Playwright · pytest · pytest-html · axe-core (via
axe-playwright-python) · Pillow · Appium (native iOS) · ruff · GitHub Actions

Versions are pinned in `requirements.txt` and `requirements-dev.txt`; CI proves
the pin set installs on Python 3.12 and 3.13 on a machine that is not the
author's.

## Author

Keoni Kakugawa — QA & Release Management Leader
20+ years in software, 15 in QA, ~6 in release management
[github.com/keonikaku/automation](https://github.com/keonikaku/automation) ·
[LinkedIn](https://www.linkedin.com/in/keonikaku)
