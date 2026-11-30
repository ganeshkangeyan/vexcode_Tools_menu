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

import pytest

from pages import open_mock, save_mock, spies
from pages.tools_menu_page import ToolsMenu
from pages.vexcode_page import VEXcodePage
from sites import SiteConfig, site_for_url


# --- Browser / context ------------------------------------------------------

@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args, pytestconfig):
    # pytest-playwright's --slowmo defaults to 0, so "or" falls back to
    # VEX_SLOWMO (default 500ms so a person can follow a headed run; use
    # VEX_SLOWMO=1 for unattended runs).
    slow_mo = pytestconfig.getoption("--slowmo") or int(os.environ.get("VEX_SLOWMO", 500))
    headless = os.environ.get("VEX_HEADLESS", "0").lower() in ("1", "true", "yes")
    return {**browser_type_launch_args, "headless": headless, "slow_mo": slow_mo}


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args, browser_name):
    args = {**browser_context_args, "viewport": {"width": 1600, "height": 900}}
    if browser_name == "chromium":  # Chromium-only permission names in Playwright
        args["permissions"] = ["clipboard-read", "clipboard-write"]
    return args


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

@pytest.fixture
def vexcode(page, site) -> VEXcodePage:
    """VEXcode loaded on a fresh Blocks project, with the Save/Open dialog
    fakes and the speech/keyboard recorders installed before the app loads.
    Every test gets a new browser context, so settings a test changes
    (theme, speech, expanded categories -- all kept in the browser's local
    storage) never leak into the next test."""
    save_mock.install(page)
    open_mock.install(page)
    spies.install(page)
    page.goto("/", timeout=60000)
    app = VEXcodePage(page, site)
    app.wait_until_loaded()
    app.close_startup_whats_new()
    return app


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
