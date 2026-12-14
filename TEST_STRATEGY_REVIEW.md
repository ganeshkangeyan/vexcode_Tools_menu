# VEXcode Tools Menu Suite: Test Strategy Review

Reviewed: the `vexcode_Tools_menu` repo (57 test functions, 8 files, Playwright + pytest, 5 products).
Tests were **not run**. This is a static review of the code, the test-case mapping and the CI setup.

---

## 1. Verdict

The suite is already above average:

- Page objects, plus one shared test set driven by per-product data in `sites.py`.
- Spies record what can't be seen directly: the speech it sends and whether a key was `preventDefault`-ed.
- Mocks for the native Save and Open pickers.
- `xfail(strict=True)` marks known bugs, so the suite reports when one gets fixed.
- `TEST_CASES.md` traces each test to its Testpad line.
- The JUnit output is split per site.

The gaps fall into four groups:

1. **Speed and flakiness.** Hard waits, cosmetic pauses, and per-test boot costs.
2. **Debuggability.** Failures are recorded as screenshots only, with no trace, video or console log.
3. **Coverage dimensions.** There are no checks for accessibility, keyboard navigation, visual changes, robustness or simulated hardware.
4. **Tooling.** Dependencies are about two years old, and there is no fast pre-merge check, flaky-test tracking or trend reporting.

---

## 2. Issues found in the current code

| # | Where | Finding | Fix |
|---|---|---|---|
| 1 | `vexcode_page.py` `close_startup_whats_new` | If a product/version **never** shows What's New, every test waits the full **30 s** before the `except` returns. Across 57 tests × 5 sites that adds up to a lot of the "takes a long time". | Measure with `pytest --durations=25`. Then either pre-seed the `<product>version` key with `add_init_script` (keep one dedicated test that What's New appears), or use `page.route` to stub the What's New content. |
| 2 | `base_page.py` `highlight_and_click` | 400 ms (+200 ms) cosmetic pause on **every** click, also in CI, on top of `slow_mo`. | Pause only when `VEX_SLOWMO > 1` / headed-demo mode. |
| 3 | Tests and pages, 10 places | `wait_for_timeout(600–1000)` fixed sleeps. They are slow on fast machines and flaky on slow ones. | Use `expect(...)` or `wait_for_function` conditions. For "does nothing" checks, wait on a positive signal first, such as the key spy having recorded the press, then assert there is no dialog. |
| 4 | `test_keyboard_shortcuts.py:81` | The first half of the `or` compares tuples to lists, so it is always `False`. It is dead code that hides what is meant. | Keep only `== list(site.shortcuts)`. |
| 5 | `test_ctrl_o_with_unsaved_changes_asks_to_save_first` | Doesn't assert `_expect_handled(vexcode, "o")`, unlike its siblings. | Add it. |
| 6 | `conftest.py` | Only a screenshot on failure. There is no Playwright trace, video, console errors, or failed network requests. | `--tracing=retain-on-failure --video=retain-on-failure`, and attach `page.on("console")` / `page.on("pageerror")` / `page.on("requestfailed")` output to the report. |
| 7 | `requirements.txt` | Playwright 1.47 / pytest-playwright 0.5.2 (2024). | Upgrade. Newer Playwright adds `to_match_aria_snapshot` (ideal for menu structure), better locator handlers and Chromium fixes. |
| 8 | `VEXcodePage.reopen()` | A real reload is never tested, because of the Cloudflare workaround. A bug that only shows on refresh (e.g. a service-worker cache) would slip through. | Get a Cloudflare bypass for the test agent (see §5). Then test real `page.reload()`. |
| 9 | `pytest.ini` `timeout = 300` | A hung test burns 5 min before failing. | 120 s is plenty. Per-test overrides for the long ones. |
| 10 | `sites.py` | Expected menu data is hand-copied from 4.68. Each VEX release is a manual re-survey. | Record the app version in the report header. Add a "golden snapshot" mode (`--update-snapshots`) that rewrites the expected menus, so a release diff is reviewed rather than retyped. |

---

## 3. New test ideas, by dimension

### 3.1 Keyboard and focus. The biggest functional gap.
The suite tests **shortcuts**, but never **navigating the Tools menu with the keyboard**. That matters for an education product, where students use keyboards, school laptops and assistive tech.
- `Escape` closes the Tools menu / a submenu / Speech Settings / Manage Sounds.
- Tab / Arrow keys reach every menu item. `Enter`/`Space` activates.
- Focus returns to the Tools button after a dialog closes.
- Focus is trapped inside modal dialogs.
- **Shortcuts behind a modal:** with Speech Settings open, Ctrl+H / Ctrl+S / Ctrl+O must not act on the page behind it.
- **Shortcuts in text inputs:** Ctrl+S while typing in the Manage Sounds name field.
- Mac: use Playwright's `ControlOrMeta` modifier. The same test then covers Cmd on WebKit/Mac runners.

### 3.2 Accessibility, automated
- **axe-core** (`axe-playwright-python`) scans on: the open Tools menu, each submenu, Speech Settings, and Manage Sounds (both themes).
- Check roles: menu items are `div.option`, likely with no `role="menu"/"menuitem"` or `aria-disabled` on the disabled Hardware items. Raise it with VEX.
- Colour contrast in **both** themes. The Testpad colour list was dropped because "High Contrast" is gone, and contrast is the useful replacement assertion.
- 200% browser zoom / 1280×720 viewport: the menu and dialogs stay usable (no clipped Voices dropdown).

### 3.3 Visual regression
Today the theme tests only prove the colours are "different from before". A visual baseline catches the real regressions: a wrong colour, a broken layout, a missing `>` icon.
- Screenshot baselines for: the Tools menu, each submenu, both themes, and the Speech and Sounds dialogs, per product.
- Mask volatile regions (the voice list depends on the OS).
- Tools: see §4.

### 3.4 Robustness and negative tests
- **Corrupt local storage:** inject garbage into `selectedTheme`, `vexSpeechSynthesisSettings` (`pitch: "abc"`, `rate: 99`) and `expandLogicCategory` before load. The app should fall back to defaults and not show a blank toolbox. Use **Hypothesis** (property-based testing) to generate the values.
- **Manage Sounds input:** an HTML/script payload as the name (`<img src=x onerror=...>`, checked for XSS in the dropdown/block), 500-char names, emoji/RTL text, `http:`/`data:`/`javascript:` URLs, a URL that 404s, a non-audio file, 50+ sounds.
- **Speech boundaries:** ArrowRight at 150% stays 150%. `Home`/`End`/`PageUp`. Closing the dialog **without** Done (X / Escape / outside click) discards changes. No voices at all: what does the dialog show?
- **Offline:** `context.set_offline(True)`, then API Reference / Download Drivers / Help iframe (GO, IQ). The app should degrade gracefully.
- **Console-error gate:** fail (or warn) any test that produced an uncaught JS error. This is cheap and catches many bugs the assertions don't look for.

### 3.5 State, persistence and interaction combinations
- **Project round-trip:** `save_mock` already captures the file bytes, so **TM-27 (sounds saved inside the project)** can be automated now. Save, inspect the JSON, then load it with `open_mock` in a fresh profile.
- Theme / Expand-Logic / Speech settings survive **New project**, **Open project** and **Blocks → Text → Blocks**.
- **Two tabs:** change the theme in tab A, open tab B. Does B pick it up, and is there a last-write-wins conflict?
- **Pairwise combinations** (theme × expanded × language × project type). Use a pairwise generator (`allpairspy`) instead of all combinations. About 10 cases cover all pairs.
- **State-machine / model-based test** for Expand/Collapse + Theme + reopen. Hypothesis `RuleBasedStateMachine` drives random sequences and checks invariants: the same block set is always offered, and the menu label matches the toolbox state.

### 3.6 Broader data-driven coverage, cheap because of the spies
- **Read Block for every block in the toolbox**, not just "when started". Iterate the flyout blocks and compare the spoken text to the rendered text. This catches untranslated or empty speech strings.
- The same check across several **languages** (es, fr, zh, ar, ...). Also flag any English text left in the Tools menu or its dialogs after switching (a pseudo-localisation check).

### 3.7 Simulated hardware, the most valuable new idea
Hardware is fully manual today. VEXcode web talks to the Brain over **Web Serial / WebUSB**. Use the same pattern as `save_mock.py`: an init script that fakes `navigator.serial` with a "connected Brain" port. That would let you automate:
- Hardware items becoming **enabled** when a device is connected, and disabled again on disconnect.
- Start / Stop / Step (Ctrl+Enter / E / L) actually sending commands. The spy records what goes down the wire.
- The firmware-update dialogs and their cancel paths, up to the actual flash step.

This needs some protocol discovery: record a real session once. Even a fake that only covers "device present" turns several manual Testpad lines into automated ones. Real flashing stays manual, on a hardware-in-the-loop bench if VEX has one.

### 3.8 Performance
- Record app boot time (Navigation Timing / LCP) and Tools-menu open latency per run, and trend them. Alert on more than 20% regression.
- **Lighthouse CI** on the landing page, once per build.

### 3.9 Platforms that match the real users
- Schools run **Chromebooks** and **iPads**. Add a WebKit run with `devices["iPad Pro 11"]` (touch, viewport) as a first approximation. Then use a device cloud for real iPad Safari and Android tablets. That covers several "manual" rows in `TEST_CASES.md`.
- Edge is already covered. Firefox is refused by the app, so add a test that **asserts the refusal message** rather than ignoring Firefox.

---

## 4. Tools worth using (market as of late 2026)

| Need | Tool | Why for this suite |
|---|---|---|
| Debug failures | **Playwright Trace Viewer** (built in) | DOM snapshots, network and console per step. Enable `retain-on-failure`, at no cost. |
| Reporting and trends | **Allure Report**, or **ReportPortal** | Step-level reports, history, flaky detection, and links from tests to Testpad IDs (`@allure.link`). Replaces hand-kept `TEST_CASES.md` drift. |
| Flaky handling | `pytest-rerunfailures` (with flaky tracking), `pytest-randomly` | Rerun once and **report** the reruns. Random order proves the tests are independent. |
| Parallel | `pytest-xdist`, Jenkins `parallel` / matrix across agents | One site per agent removes the "one machine overloaded" constraint, so the 1 h run drops to roughly 15 min. |
| Accessibility | **axe-core** via `axe-playwright-python` | WCAG 2.2 rules, one call per screen. |
| Visual | **Argos CI** or **Percy** (Playwright SDKs); **Applitools Eyes** (AI diffing, more costly); or `pytest-playwright-visual-snapshot` (free, local) | Theme and dialog baselines per product. |
| Property / model-based | **Hypothesis** (incl. stateful testing), `allpairspy` | Storage fuzzing, state machines, pairwise combos. |
| Real devices | **BrowserStack** / **LambdaTest** / **Sauce Labs** | Real iPad Safari, Android tablets, Mac (Cmd keys). |
| Synthetic monitoring | **Checkly** (Playwright-based) | A 3-test Tools smoke check against production every hour, with alerts when VEX deploys break it. Needs the Cloudflare allow-list. |
| Performance | **Lighthouse CI** | Boot and performance budgets. |
| AI-assisted | **Playwright MCP** with an AI agent; **Playwright test agents** (planner/generator/healer, in Playwright Test for JS/TS) | Exploratory "try to break the Tools menu" sessions, drafting tests from Testpad lines, and suggesting locator fixes after a release. Use them to **draft and explore**. A human still reviews everything that gets committed. |
| Test management | Keep Testpad, or move to **Qase** / **TestRail** / **Xray** if you need two-way automation sync | Automated results push back to the manual cases. |
| Code quality | `ruff`, `mypy`, `pre-commit` | Catches bugs like #4 before review. |

---

## 5. Infrastructure changes that unlock everything else

1. **Ask VEX for a Cloudflare bypass for test traffic.** This can be a WAF skip rule keyed on a secret header (sent with Playwright `extra_http_headers`) or the agent's IP. That one change gives:
   - headless runs and xdist parallelism, which make the suite much faster;
   - real `page.reload()` tests;
   - Checkly monitoring and device-cloud runs.

   Don't disguise headless mode. The README is right on that.
2. **Ask VEX for `data-testid` attributes** on the menu and dialogs. That replaces the text and class locators (`.v5sounds.flex_column`, `#settings_menu > .option`) and the Blockly-internal `evaluate` calls, which break when VEX restyles or upgrades Blockly.
3. **Tiered runs:**
   - `smoke` marker (about 8 tests, under 5 min): on every VEX staging deploy.
   - Full suite: nightly, as now.
   - Extended (visual, a11y, i18n, devices): weekly.
4. **A pre-merge check that needs no browser** (GitHub Actions, about 1 min):
   - `ruff`;
   - `pytest --collect-only` for all five sites;
   - unit tests for `sites.py` / `site_for_url` / `run_ci.py`.

   This catches a broken suite before it wastes a nightly run.

---

## 6. Suggested order

| Priority | Item | Effort | Payoff |
|---|---|---|---|
| P0 | Trace/video/console capture on failure (#6) | 1 h | Every future failure is diagnosable |
| P0 | Measure `--durations`, fix the What's New wait and the cosmetic pauses (#1, #2) | half a day | Likely a large cut in run time |
| P0 | Replace hard sleeps (#3); small fixes #4, #5, #9 | 1 day | Less flakiness |
| P1 | Keyboard navigation + Escape + shortcuts-behind-modal tests (§3.1) | 1–2 days | Real user-facing gap |
| P1 | axe-core scans (§3.2), console-error gate (§3.4) | 1 day | Cheap, broad |
| P1 | TM-27 via `save_mock` (§3.5); Read Block over all blocks (§3.6) | 1 day | Uses mocks that already exist |
| P1 | Cloudflare bypass request + Jenkins parallel agents (§5) | external | Faster runs; unblocks more tests |
| P2 | Visual baselines, Allure, smoke tier, pre-merge check | 2–3 days | Regression safety, visibility |
| P2 | Storage fuzzing / state-machine tests (Hypothesis) | 2 days | Robustness |
| P3 | Web Serial hardware fake (§3.7) | 1–2 weeks | Automates the largest manual block |
| P3 | Device cloud (iPad/Chromebook), Checkly monitoring, AI-assisted exploratory runs | ongoing | Real-user coverage |
