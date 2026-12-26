# VEXcode — Tools Menu Regression Suite

Playwright + pytest tests for the **Tools** menu of the VEXcode web apps.
One shared set of tests runs on all five products; what differs per
product lives in `sites.py`.

| Product | Site |
|---|---|
| VEXcode V5 | https://codev5.vex.com/ |
| VEXcode IQ | https://codeiq.vex.com/ |
| VEXcode EXP | https://codeexp.vex.com/ |
| VEXcode 123 | https://code123.vex.com/ |
| VEXcode GO | https://codego.vex.com/ |

This is a separate repository from the File menu suite (`vexcode_file_menu`).
It copies the few shared building blocks it needs (browser setup,
What's New handling, the Save/Open dialog fakes, the CI runner) so the two
suites never depend on each other.

`TEST_CASES.md` maps every test to its Testpad line (IQ script 478, lines
288–598), and lists what's manual and which Testpad lines are out of date.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (source .venv/bin/activate on Linux/Mac)
pip install -r requirements.txt
playwright install chromium
```

## Run

```bash
pytest                                         # V5 (default site)
pytest --base-url=https://codeiq.vex.com/      # another product
pytest -m speech                               # one Tools area (see markers below)
pytest --project=python                        # one project type: blocks, python, cpp
pytest --cases=TL-03,IQT-20                    # only these cases (--skip-cases leaves cases out)
pytest --html=report.html --self-contained-html
```

Markers: `tools_menu`, `theme`, `shortcuts`, `speech`, `hardware`, `drivers`,
`api_reference`, `logic_categories`, `sounds`, and the project types `blocks`,
`python`, `cpp`.

`VEX_SLOWMO=<ms>` sets the pause between actions (default 500 ms so a person
can follow along; use `VEX_SLOWMO=1` for unattended runs).

**Headed only.** Cloudflare in front of the VEXcode sites blocks headless
Chrome, so tests open real browser windows. On a Linux server use `xvfb-run`
(the Jenkinsfile does this). Don't try to disguise headless Chrome; ask VEX
to allow-list the machine instead if headless is needed.

### Test builds

```bash
pytest --base-url=https://staging.codev5.vex.com/           # subdomain of a product: recognised
pytest --base-url=https://codev5-staging.vex.com/ --site=v5 # anything else: name the product
```

**A test site that asks for a username and password** (such as `https://test-codeexp.vex.com/`): create `vexcode_test_sites.env` in your user folder (`C:\Users\<you>\`) with the two lines below. Runs from a terminal and from Jenkins on the same account use it. Never put it in Git.

```
VEX_SITE_USER=
VEX_SITE_PASSWORD=
```

## How the tricky parts are tested

| Area | How |
|---|---|
| **Keyboard shortcuts** | Playwright presses the keys into the page — to VEXcode the same as a physical keyboard; no on-screen keyboard. Each test also checks VEXcode *handled* the key (blocked the browser's own Ctrl+H / Ctrl+S / Ctrl+O action) — `pages/spies.py`. |
| **Ctrl+O / Ctrl+S** | No browser test can click the Windows Open / Save window, so only that window is replaced (`pages/browser_files.py`, same as the File menu suite). VEXcode writes and reads real files in the test browser's private storage, and the tests check what is in them. |
| **Speech** | A test can't hear, so it checks what VEXcode asks the browser to say — text, voice, pitch, speed (`pages/spies.py`). The speech really runs, at volume 0, so Test Voice → Stop behaves as for a user. Voices come from the operating system; tests needing a voice skip on a machine without any. |
| **"Kept after refresh"** | Reloading the tab sends the automated browser to Cloudflare's "Performing security verification" page, which never completes. So these tests open VEXcode again in a **new tab** of the same browser profile — the same check (VEXcode reads the saved setting when it starts). |
| **API Reference / Download Drivers** | Both open a new tab; the test checks its address. Download Drivers opens VEX's driver link, so nothing is downloaded. |
| **Hardware** | Only "listed and disabled without a Brain". Real firmware actions are manual. |

A test that uses the `project` fixture runs in a Blocks, a Python and a C++
project. The browser is started so that it can't reach VEX's feedback server.

Every test gets a fresh browser profile, so settings a test changes (theme,
speech, expanded categories — kept in the browser's local storage) never
leak into the next test.

## Per-site settings (`sites.py`)

| Setting | Meaning |
|---|---|
| `tools_items` | Top-level Tools items in a Blocks project, in order |
| `text_tools_items` | Tools items in Python / C++ projects (empty: no text projects) |
| `shortcuts` | Keyboard Shortcuts submenu rows (123 / GO add Step, Ctrl + l) |
| `hardware_items` | Hardware submenu rows |
| `api_reference_url` | Where API Reference opens |
| `drivers_url` | Where Download Drivers opens (IQ / EXP) |
| `language_dialog`, `project_type_choice` | How to start a text project on that product |

Tests for an item a product doesn't have are skipped with a reason, via
`@pytest.mark.requires("item:Download Drivers")` and similar.

## Jenkins

Same setup as the File menu suite: `Jenkinsfile` + `tools/run_ci.py`, build
parameters `SITES`, `TEST_URL`, `BROWSER`, `MARKERS`, `PROJECT`, `CASES`,
`SKIP_CASES`. Scheduled weekday nights
around **3 AM**, after the File menu suite's 1 AM run on the same agent.

```bash
python tools/run_ci.py                               # all five sites, one at a time
python tools/run_ci.py --sites=v5,iq --markers=speech
python tools/run_ci.py --sites=v5 --test-url=https://codev5-staging.vex.com/
```

## Layout

```
conftest.py              fixtures: browser, site, vexcode (app loaded), tools (Tools menu)
sites.py                 per-product Tools menu data
pages/
  base_page.py           What's New auto-close, highlight-and-click
  vexcode_page.py        workspace, toolbox, theme, Help panel, text projects, reopen()
  tools_menu_page.py     ToolsMenu, SpeechSettingsDialog, ManageSoundsDialog
  spies.py               speech + keyboard recorders
  browser_files.py       real files instead of the Windows file window
kinds.py                 project types: Blocks, Python, C++
tests/
  test_tools_menu.py     the menu itself
  test_theme.py
  test_keyboard_shortcuts.py
  test_speech_settings.py
  test_hardware.py
  test_new_tab_items.py  API Reference, Download Drivers
  test_logic_categories.py
  test_manage_sounds.py  (V5)
tools/run_ci.py          CI runner used by the Jenkinsfile
TEST_CASES.md            test cases ↔ Testpad lines, manual cases, Testpad corrections
```
