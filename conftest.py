"""
Shared pytest fixtures for the VEXcode Tools menu suite.

Headed Chromium by default (Cloudflare in front of the VEXcode sites blocks
headless Chrome -- see README). The same tests run against any VEXcode
product: --base-url picks the site, sites.py holds what each product's
Tools menu contains, and @pytest.mark.requires(...) skips cases for items a
product doesn't have.
"""
import base64
import os
import re

import pytest

from kinds import KINDS, kind_param
from pages import spies
from pages.base_page import BasePage
from pages.browser_files import BrowserFiles
from pages.tools_menu_page import ToolsMenu
from pages.vexcode_page import VEXcodePage
from sign_in import context_args, open_page
from sites import SiteConfig, site_for_url

# The live Feedback server. A browser switch, so no test can ever reach it.
BLOCK_FEEDBACK_SERVER = "--host-resolver-rules=MAP *feedback*.vexcode.cloud ~NOTFOUND"


# --- Browser / context ------------------------------------------------------

@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args, pytestconfig):
    # pytest-playwright's --slowmo defaults to 0, so "or" falls back to
    # VEX_SLOWMO (default 500ms so a person can follow a headed run; use
    # VEX_SLOWMO=1 for unattended runs).
    slow_mo = pytestconfig.getoption("--slowmo") or int(os.environ.get("VEX_SLOWMO", 500))
    headless = os.environ.get("VEX_HEADLESS", "0").lower() in ("1", "true", "yes")
    BasePage.watching = slow_mo > 50     # highlights only help a person
    return {**browser_type_launch_args, "headless": headless, "slow_mo": slow_mo,
            "args": [*browser_type_launch_args.get("args", []), BLOCK_FEEDBACK_SERVER]}


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {**browser_context_args, "viewport": {"width": 1600, "height": 900}}


@pytest.fixture
def context(new_context, base_url):
    return new_context(**context_args(base_url))     # signs in to protected test sites


# --- Options -----------------------------------------------------------------

def pytest_addoption(parser):
    parser.addoption(
        "--site", action="store", default=None,
        help="Which VEXcode product the site under test is: v5, 123, go, exp or iq. "
             "Falls back to VEX_SITE. Only needed for a test build whose URL doesn't "
             "show it -- production hosts and their subdomains are recognised.",
    )
    parser.addoption(
        "--sites", action="store", default=None,
        help="Comma-separated site URLs to run the whole suite against, once per "
             "site. Falls back to VEX_SITES.",
    )
    parser.addoption(
        "--project", action="store", default=None,
        help="Project types to test: blocks, python, cpp or a comma list. Falls back to "
             "VEX_PROJECT. A test that goes from one type to another counts as the type it starts in.",
    )
    parser.addoption(
        "--cases", action="store", default=None,
        help="Run only these case IDs, e.g. TL-03,IQT-20 (see TEST_CASES.md). Falls back to VEX_CASES.",
    )
    parser.addoption(
        "--skip-cases", action="store", default=None,
        help="Leave these case IDs out. Falls back to VEX_SKIP_CASES.",
    )


def _list_option(config, name: str) -> list:
    raw = config.getoption(f"--{name}") or os.environ.get("VEX_" + name.upper().replace("-", "_")) or ""
    return [x.strip() for x in raw.split(",") if x.strip()]


def _case_ids(item) -> set:
    """The case IDs at the start of the test's description, e.g. IQT-19, TL-03."""
    first = (item.function.__doc__ or "").strip().split("\n")[0].split(":")[0]
    return set(re.findall(r"\b(?:IQT|TM|TL)-\d+\b", first))


@pytest.hookimpl(tryfirst=True)     # before -m is applied
def pytest_collection_modifyitems(config, items):
    for item in items:
        if not any(item.get_closest_marker(k) for k in KINDS):
            item.add_marker("blocks")       # tests that don't choose a type use the Blocks start project
    kinds = [k.lower() for k in _list_option(config, "project") if k.lower() != "all"]
    only = {c.upper() for c in _list_option(config, "cases")}
    skip = {c.upper() for c in _list_option(config, "skip-cases")}
    if set(kinds) - set(KINDS):
        raise pytest.UsageError(f"--project: use {', '.join(KINDS)} -- not {', '.join(set(kinds) - set(KINDS))}")
    ids = {item: _case_ids(item) for item in items}
    unknown = (only | skip) - set().union(*ids.values()) if items else set()
    if unknown:
        raise pytest.UsageError(f"No test has the case ID {', '.join(sorted(unknown))} (see TEST_CASES.md)")
    keep = [i for i in items
            if (not kinds or any(i.get_closest_marker(k) for k in kinds))
            and (not only or ids[i] & only) and not ids[i] & skip]
    config.hook.pytest_deselected(items=[i for i in items if i not in set(keep)])
    items[:] = keep


def _requested_sites(config) -> list:
    raw = config.getoption("--sites") or os.environ.get("VEX_SITES")
    return [s.strip().rstrip("/") + "/" for s in raw.split(",") if s.strip()] if raw else []


def pytest_generate_tests(metafunc):
    if "base_url" in metafunc.fixturenames:
        sites = _requested_sites(metafunc.config)
        if len(sites) > 1:
            metafunc.parametrize("base_url", sites)


# --- Site settings / skipping ------------------------------------------------

@pytest.fixture
def site(base_url, pytestconfig) -> SiteConfig:
    override = pytestconfig.getoption("--site") or os.environ.get("VEX_SITE")
    return site_for_url(base_url, override)


def _site_has(site: SiteConfig, feature: str) -> bool:
    if feature.startswith("item:"):
        return site.has_item(feature.split(":", 1)[1])
    if feature == "text":
        return bool(site.text_languages)
    if feature == "blocks":
        return True
    if feature in ("python", "cpp"):
        return feature in site.text_languages
    if feature == "step_shortcut":
        return site.has_step_shortcut
    raise ValueError(f"Unknown requires() feature {feature!r}")


@pytest.fixture(autouse=True)
def _skip_unsupported_features(request):
    """@pytest.mark.requires("item:Download Drivers") etc. skips the test on
    products without that feature, so the report says why instead of failing."""
    markers = list(request.node.iter_markers("requires"))
    if not markers or "base_url" not in request.fixturenames:
        return
    site = request.getfixturevalue("site")
    for m in markers:
        for feature in m.args:
            if not _site_has(site, feature):
                pytest.skip(f"{site.product} has no {feature.split(':', 1)[-1]!r}")


# --- App fixtures --------------------------------------------------------------

def _note_version(record, site, page):
    """The VEXcode version under test, for the JUnit report."""
    version = page.evaluate("() => Object.entries(localStorage).find(([k]) => /version$/i.test(k))?.[1] || ''")
    record("vexcode_version", f"{site.key} {version}")


@pytest.fixture(scope="session")
def _noted() -> set:
    return set()        # sites whose version is already in the report


@pytest.fixture
def vexcode(page, site, _noted, record_testsuite_property) -> VEXcodePage:
    """VEXcode loaded on a fresh Blocks project, with the Save/Open file
    windows replaced (pages/browser_files.py) and the speech/keyboard recorders installed before the app loads.
    Every test gets a new browser context, so settings a test changes
    (theme, speech, expanded categories -- all kept in the browser's local
    storage) never leak into the next test."""
    BrowserFiles.install(page)
    spies.install(page)
    open_page(page, "/")
    app = VEXcodePage(page, site)
    app.wait_until_loaded()
    app.close_startup_whats_new()
    if site.key not in _noted:
        _noted.add(site.key)
        _note_version(record_testsuite_property, site, page)
    return app


@pytest.fixture(params=[kind_param(k) for k in KINDS])
def kind(request) -> str:
    """Runs the test in a Blocks, a Python and a C++ project."""
    return request.param


@pytest.fixture
def project(vexcode, kind) -> VEXcodePage:
    """VEXcode with an untouched new project of that type open."""
    if kind != "blocks":
        vexcode.start_text_project(kind)
    vexcode.kind = kind
    return vexcode


@pytest.fixture
def tools(vexcode, page, site) -> ToolsMenu:
    return ToolsMenu(page, site)


# --- Screenshot on failure (pytest-html) -----------------------------------------

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when not in ("setup", "call") or not report.failed:
        return
    page = item.funcargs.get("page")
    pytest_html = item.config.pluginmanager.getplugin("html")
    if page is None or pytest_html is None:
        return
    try:
        shot = base64.b64encode(page.screenshot(full_page=True)).decode("ascii")
    except Exception:
        return
    extras = getattr(report, "extras", [])
    extras.append(pytest_html.extras.image(shot, mime_type="image/png"))
    report.extras = extras
