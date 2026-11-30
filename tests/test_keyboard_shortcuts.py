"""
Tools > Keyboard Shortcuts, and the shortcuts themselves.

How shortcuts are tested: Playwright presses the keys into the page, which
to VEXcode is the same as a physical keyboard. No on-screen keyboard is
involved. Each test also checks VEXcode *handled* the key -- it blocked
the browser's own action for it (Ctrl+H = History, Ctrl+S = Save page,
Ctrl+O = Open file); see pages/spies.py.

Manual only (not here): Start/Stop/Step actually running a project (needs a
Brain/robot), the Windows On-Screen Keyboard app (Testpad 411), Mac (Cmd),
tablets (Testpad 402-406).

Confirmed live 2026-11-28 (V5): Ctrl+O on a fresh project asks for a file;
Ctrl+S on a new project opens the save dialog, and once saved, saves again
without one.
"""
import pytest
from playwright.sync_api import expect

from pages import open_mock, save_mock, spies
from pages.tools_menu_page import ToolsMenu
from pages.vexcode_page import UnsavedChangesDialog

pytestmark = pytest.mark.shortcuts


def _press(vexcode, keys: str):
    vexcode.page.keyboard.press(keys)
    vexcode.page.wait_for_timeout(800)


def _expect_handled(vexcode, key: str):
    presses = [p for p in spies.key_presses(vexcode.page) if p["key"] == key]
    assert presses, f"Ctrl+{key} never reached the page"
    assert all(p["prevented"] for p in presses), (
        f"VEXcode didn't handle Ctrl+{key} -- the browser's own action for it would run")


def _expect_no_dialog(vexcode):
    dialogs = vexcode.page.locator(".prompt_window:visible")
    assert not dialogs.count(), "A dialog opened: " + dialogs.first.inner_text()


# --- The submenu -------------------------------------------------------------------

def test_shortcuts_submenu_lists_this_products_shortcuts(tools, site):
    """IQT-13, Testpad 325-328: Start Ctrl + Enter, Stop Ctrl + e, Open Help
    Ctrl + h (plus Step Ctrl + l on 123 and GO)."""
    rows = tools.open_submenu("Keyboard Shortcuts")
    assert [(r["label"], r["shortcut"]) for r in rows] == [list(s) for s in site.shortcuts] or \
        [(r["label"], r["shortcut"]) for r in rows] == list(site.shortcuts)


def test_clicking_open_help_entry_opens_help(tools, vexcode):
    """IQT-14, Testpad 330: clicking "Open Help" in the submenu does the
    same as Ctrl+H (confirmed live 2026-11-28 -- the entries aren't just
    a list)."""
    tools.open_submenu("Keyboard Shortcuts")
    tools.submenu_item("Open Help").click()
    vexcode.expect_help_open()


def test_clicking_start_stop_entries_without_a_brain_does_nothing(tools, vexcode, site):
    """IQT-14 / Testpad 330 + 409: with no Brain, the Start / Stop (/ Step)
    entries do nothing -- no dialog, project unchanged."""
    blocks = vexcode.top_block_count()
    for name, _ in site.shortcuts:
        if name == "Open Help":
            continue
        tools.open_submenu("Keyboard Shortcuts")
        tools.submenu_item(name).click()
        vexcode.page.wait_for_timeout(800)
        _expect_no_dialog(vexcode)
        tools.close()
    assert vexcode.top_block_count() == blocks


# --- Ctrl + H ----------------------------------------------------------------------

def test_ctrl_h_opens_help(vexcode):
    """IQT-15, Testpad 334/347-349."""
    vexcode.click_workspace()
    _press(vexcode, "Control+h")
    vexcode.expect_help_open()
    _expect_handled(vexcode, "h")


def test_ctrl_h_when_help_is_open_keeps_it_open(vexcode):
    """IQT-16, Testpad 410: no action when Help is already open."""
    vexcode.click_workspace()
    _press(vexcode, "Control+h")
    vexcode.expect_help_open()
    _press(vexcode, "Control+h")
    vexcode.expect_help_open()


# --- Ctrl + O / Ctrl + S -----------------------------------------------------------

def test_ctrl_o_asks_for_a_project_file(vexcode):
    """IQT-18, Testpad 351-353/356: Ctrl+O opens the open-file dialog
    (here the suite's fake -- nothing is really opened; with no file
    chosen it behaves like the user cancelling)."""
    vexcode.click_workspace()
    _press(vexcode, "Control+o")
    assert len(open_mock.get_calls(vexcode.page)) == 1, "Ctrl+O didn't ask for a file"
    _expect_handled(vexcode, "o")


def test_ctrl_o_with_unsaved_changes_asks_to_save_first(vexcode):
    """IQT-17, Testpad 354-355: a never-saved project with changes shows
    the "Save now?" prompt instead of opening straight away."""
    vexcode.add_unsaved_blocks_change()
    _press(vexcode, "Control+o")
    UnsavedChangesDialog(vexcode.page).expect_visible()
    assert open_mock.get_calls(vexcode.page) == [], "Asked for a file before resolving the prompt"


def test_ctrl_s_saves_a_new_project_through_the_save_dialog(vexcode, site):
    """IQT-19, Testpad 357-361: on a new project Ctrl+S opens the save
    dialog (the suite's fake) with this product's file type, and saves."""
    vexcode.click_workspace()
    _press(vexcode, "Control+s")
    calls = save_mock.get_calls(vexcode.page)
    assert len(calls) == 1, "Ctrl+S didn't open the save dialog"
    assert calls[0].get("suggestedName", "").endswith(site.project_extension)
    vexcode.expect_saved_status("Saved")
    assert save_mock.get_saved_files(vexcode.page)[-1]["content"], "Nothing was written"
    _expect_handled(vexcode, "s")


def test_ctrl_s_on_a_saved_project_saves_without_a_dialog(vexcode):
    """IQT-20, Testpad 362: once saved, Ctrl+S saves the latest changes
    straight away -- no second save dialog."""
    vexcode.click_workspace()
    _press(vexcode, "Control+s")
    vexcode.expect_saved_status("Saved")
    size_before = len(save_mock.get_saved_files(vexcode.page)[-1]["content"])
    vexcode.add_unsaved_blocks_change()
    _press(vexcode, "Control+s")
    vexcode.expect_saved_status("Saved")
    assert len(save_mock.get_calls(vexcode.page)) == 1, "Ctrl+S opened the save dialog again"
    assert len(save_mock.get_saved_files(vexcode.page)[-1]["content"]) > size_before, (
        "The new block wasn't written to the project file")


# --- Start / Stop / Step without a Brain ----------------------------------------------

def test_start_stop_shortcuts_without_a_brain_do_nothing(vexcode, site):
    """IQT-22, Testpad 409: with no Brain/robot connected, Ctrl+Enter,
    Ctrl+E (and Ctrl+L on 123/GO) do nothing -- no dialog, project
    unchanged -- but VEXcode still handles the keys."""
    blocks = vexcode.top_block_count()
    vexcode.click_workspace()
    keys = [("Control+Enter", "enter"), ("Control+e", "e")]
    if site.has_step_shortcut:
        keys.append(("Control+l", "l"))
    for combo, key in keys:
        _press(vexcode, combo)
        _expect_no_dialog(vexcode)
        _expect_handled(vexcode, key)
    assert vexcode.top_block_count() == blocks


# --- Language -----------------------------------------------------------------------

def test_shortcut_names_translated_and_still_work_after_language_change(vexcode, page, site):
    """IQT-21, Testpad 412-414: in another language the shortcut names are
    translated, and the shortcuts still work."""
    tools = ToolsMenu(page, site)
    english = [r["label"] for r in tools.open_submenu("Keyboard Shortcuts")]
    tools.close()
    vexcode.set_language("es")
    tools.open()
    # the menu's own labels are translated too, so open the submenu by position
    tools.menu.locator(":scope > .option").nth(list(site.tools_items).index("Keyboard Shortcuts")).click()
    rows = page.evaluate("""() => [...document.querySelectorAll('.dropdownmenu_options.submenu.active .option')]
        .map(o => o.innerText.split('\\n').map(s => s.trim()).filter(Boolean))""")
    spanish = [r[0] for r in rows]
    assert len(spanish) == len(english)
    assert spanish != english, f"Shortcut names weren't translated: {spanish}"
    assert [r[1] for r in rows] == [s for _, s in site.shortcuts], "Key combinations changed"
    tools.close()
    vexcode.click_workspace()
    _press(vexcode, "Control+h")
    expect(vexcode.help_panel).to_be_visible(timeout=5000)
    _expect_handled(vexcode, "h")


# --- Text projects ------------------------------------------------------------------

@pytest.mark.parametrize("language", [
    pytest.param("python", marks=pytest.mark.requires("python")),
    pytest.param("cpp", marks=pytest.mark.requires("cpp")),
])
def test_text_project_lists_shortcuts_and_ctrl_h_opens_help(vexcode, page, site, language):
    """IQT-27..29, Testpad 364-367/373/386-388: same shortcuts listed in a
    Python / C++ project, and Ctrl+H opens Help.

    With the cursor *inside* the code editor, Ctrl+H opens the editor's own
    Find & Replace instead (confirmed 2026-11-28) -- see TEST_CASES.md; so
    the key is pressed with focus outside the editor."""
    vexcode.start_text_project(language)
    tools = ToolsMenu(page, site)
    rows = tools.open_submenu("Keyboard Shortcuts")
    assert [(r["label"], r["shortcut"]) for r in rows] == list(site.text_project_shortcuts)
    tools.close()
    vexcode.focus_outside_editors()
    _press(vexcode, "Control+h")
    vexcode.expect_help_open(text_project=True)
    _expect_handled(vexcode, "h")
