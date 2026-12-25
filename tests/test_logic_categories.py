"""
Tools > Expand Logic Categories / Collapse Logic Categories.

Expanding replaces the single "Logic" toolbox category with Control, Timer,
Events, Operators, Variables, My Blocks, Comments (same on every product,
confirmed 2026-11-28 -- Testpad 579 says "Time" and lists Switch, but the
live category is "Timer" and Switch is there before expanding too). The
choice is kept in local storage (expandLogicCategory).
"""
import pytest

from pages.tools_menu_page import ToolsMenu
from sites import LOGIC_SUBCATEGORIES

pytestmark = [pytest.mark.logic_categories, pytest.mark.requires("item:Expand Logic Categories")]

EXPAND, COLLAPSE = "Expand Logic Categories", "Collapse Logic Categories"


def _expected_expanded(collapsed: list) -> list:
    i = collapsed.index("Logic")
    return collapsed[:i] + list(LOGIC_SUBCATEGORIES) + collapsed[i + 1:]


def _selected_category(vexcode) -> str:
    return vexcode.page.evaluate("() => Blockly.getMainWorkspace().getToolbox().getSelectedItem().getName()")


def _heading_in_view(vexcode, heading: str) -> bool:
    return vexcode.page.evaluate("""(heading) => {
        const label = [...document.querySelectorAll('.blocklyFlyoutLabelText')].find(e => e.textContent.trim() === heading);
        if (!label) return false;
        const l = label.getBoundingClientRect(), f = document.querySelector('.blocklyFlyout').getBoundingClientRect();
        return l.top >= f.top && l.bottom <= f.bottom;
    }""", heading)


def test_expand_replaces_logic_with_its_subcategories(tools, vexcode):
    """IQT-63, Testpad 578-579."""
    collapsed = vexcode.toolbox_categories()
    tools.choose(EXPAND)
    assert vexcode.toolbox_categories() == _expected_expanded(collapsed)


def test_menu_item_flips_between_expand_and_collapse(tools):
    """IQT-65, IQT-69, Testpad 581/587."""
    tools.choose(EXPAND)
    assert tools.labels()[-1] == COLLAPSE
    tools.choose(COLLAPSE)
    assert tools.labels()[-1] == EXPAND


def test_clicking_each_expanded_category_jumps_to_it(tools, vexcode):
    """IQT-64, Testpad 580."""
    tools.choose(EXPAND)
    for name in LOGIC_SUBCATEGORIES:
        vexcode.toolbox_category(name).click()
        vexcode.page.wait_for_timeout(600)
        assert _selected_category(vexcode) == name
        # Its heading (just "Control", ... once expanded) is now in view. (Not
        # "the list scrolled": the last categories sit at the bottom, where
        # the list can't scroll any further.)
        assert _heading_in_view(vexcode, name), f"Clicking {name!r} didn't show its blocks"


def test_expand_and_collapse_keep_every_logic_block(tools, vexcode):
    """IQT-66, IQT-70, Testpad 582/588: the same blocks are offered, only
    grouped differently."""
    offered = sorted(vexcode.flyout_block_types())
    tools.choose(EXPAND)
    assert sorted(vexcode.flyout_block_types()) == offered
    tools.choose(COLLAPSE)
    assert sorted(vexcode.flyout_block_types()) == offered


def test_collapse_brings_back_single_logic_category(tools, vexcode):
    """IQT-67, Testpad 584-585."""
    collapsed = vexcode.toolbox_categories()
    tools.choose(EXPAND)
    tools.choose(COLLAPSE)
    assert vexcode.toolbox_categories() == collapsed
    assert "Logic" in collapsed


def test_clicking_logic_jumps_to_top_of_logic_blocks(tools, vexcode):
    """IQT-68, Testpad 586."""
    tools.choose(EXPAND)
    tools.choose(COLLAPSE)
    vexcode.toolbox_category(vexcode.toolbox_categories()[0]).click()  # start from the top
    vexcode.page.wait_for_timeout(600)
    vexcode.toolbox_category("Logic").click()
    vexcode.page.wait_for_timeout(800)
    assert _selected_category(vexcode) == "Logic"
    offset = vexcode.page.evaluate("""() => {
        const label = [...document.querySelectorAll('.blocklyFlyoutLabelText')].find(e => e.textContent.trim() === 'Logic');
        const flyout = document.querySelector('.blocklyFlyout');
        return label.getBoundingClientRect().top - flyout.getBoundingClientRect().top;
    }""")
    assert 0 <= offset < 80, f"The 'Logic' heading isn't at the top of the block list (offset {offset}px)"


def test_expanded_categories_kept_when_vexcode_reopened(tools, vexcode, site):
    """IQT-71 (new)."""
    tools.choose(EXPAND)
    expanded = vexcode.toolbox_categories()
    vexcode.reopen()
    assert vexcode.toolbox_categories() == expanded
    assert ToolsMenu(vexcode.page, site).labels()[-1] == COLLAPSE
