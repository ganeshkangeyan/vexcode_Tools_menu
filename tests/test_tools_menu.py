"""
The Tools menu itself: which items each product shows, in which order,
which have submenus, and opening/closing.

Testpad references are to the IQ "Blockly Editor" script (478), lines
288-598; "new" = on the live app but not in Testpad.
"""
import pytest

pytestmark = pytest.mark.tools_menu

SUBMENU_ITEMS = {"Theme", "Keyboard Shortcuts", "Hardware"}


def test_tools_menu_lists_items_in_order(tools, site):
    """TM-01 (new): Tools shows exactly this product's items, in order."""
    assert tools.labels() == list(site.tools_items)


def test_tools_menu_closes_when_clicked_again(tools):
    """TM-02 (new)."""
    tools.open()
    tools.button.click()
    tools.expect_closed()


def test_tools_menu_closes_on_outside_click(tools, vexcode):
    """TM-02 (new)."""
    tools.open()
    vexcode.click_workspace()
    tools.expect_closed()


def test_only_theme_shortcuts_and_hardware_have_submenus(tools):
    """TM-03, Testpad 327/366: items with a submenu show a ">" marker."""
    with_submenu = {i["label"] for i in tools.items() if i["submenu"]}
    assert with_submenu == SUBMENU_ITEMS & set(tools.labels())


@pytest.mark.parametrize("language", [
    pytest.param("python", marks=pytest.mark.requires("python")),
    pytest.param("cpp", marks=pytest.mark.requires("cpp")),
])
def test_text_project_tools_menu(tools, vexcode, site, language):
    """Testpad 472-482: in a Python / C++ project, Speech Settings (and
    Theme, Expand Logic) are not in the Tools menu."""
    vexcode.start_text_project(language)
    labels = tools.labels()
    assert labels == list(site.text_tools_items[language])
    assert "Speech Settings" not in labels
