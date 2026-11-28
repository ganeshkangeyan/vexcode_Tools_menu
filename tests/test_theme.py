"""
Tools > Theme: Standard / Classic.

Checks that the theme switches, sticks after a reload, and that switching
doesn't break the project or toolbox. No exact colour values (agreed
2026-11-28): Testpad's colour list (lines 291-311) describes an old "High
Contrast" theme the app no longer has.

Confirmed live 2026-11-26: Blockly reports the theme as "VEXcode"
(Standard) / "OLD_THEME" (Classic); the choice is kept in the browser's
local storage (selectedTheme).
"""
import pytest

pytestmark = [pytest.mark.theme, pytest.mark.requires("item:Theme")]

STANDARD, CLASSIC = "VEXcode", "OLD_THEME"


def test_theme_submenu_offers_standard_and_classic(tools):
    """TM-04, Testpad 291 (now Standard / Classic)."""
    assert [r["label"] for r in tools.open_submenu("Theme")] == ["Standard", "Classic"]


def test_fresh_browser_uses_standard_theme(vexcode):
    """TM-07 / Testpad 295: with nothing stored (fresh browser profile),
    the default theme is Standard."""
    assert vexcode.workspace_theme() == STANDARD


def test_classic_theme_applies_and_changes_block_colours(tools, vexcode):
    """TM-05, Testpad 290-293: Classic is applied and the blocks change colour."""
    colours_before = vexcode.toolbox_block_colours()
    tools.choose_from_submenu("Theme", "Classic")
    assert vexcode.workspace_theme() == CLASSIC
    assert vexcode.toolbox_block_colours() != colours_before


def test_classic_theme_kept_when_vexcode_reopened(tools, vexcode):
    """TM-06, Testpad 294 ("refreshing keeps the theme"). Reopened in a new
    tab rather than refreshed -- see VEXcodePage.reopen() for why."""
    tools.choose_from_submenu("Theme", "Classic")
    vexcode.reopen()
    assert vexcode.workspace_theme() == CLASSIC


def test_switching_back_to_standard_restores_colours(tools, vexcode):
    """TM-07 (new)."""
    colours_standard = vexcode.toolbox_block_colours()
    tools.choose_from_submenu("Theme", "Classic")
    tools.choose_from_submenu("Theme", "Standard")
    assert vexcode.workspace_theme() == STANDARD
    assert vexcode.toolbox_block_colours() == colours_standard


def test_theme_change_keeps_blocks_and_toolbox(tools, vexcode):
    """TM-08, Testpad 296-301/312: changing theme only changes the look --
    the project's blocks, the toolbox categories and the blocks on offer
    all stay the same."""
    vexcode.add_unsaved_blocks_change()
    blocks, categories, offered = (vexcode.top_block_count(), vexcode.toolbox_categories(),
                                   sorted(vexcode.flyout_block_types()))
    for theme in ("Classic", "Standard"):
        tools.choose_from_submenu("Theme", theme)
        assert vexcode.top_block_count() == blocks
        assert vexcode.toolbox_categories() == categories
        assert sorted(vexcode.flyout_block_types()) == offered
