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

The `project` fixture runs a test in a Blocks, a Python and a C++ project.
"""
import pytest
from playwright.sync_api import expect

from kinds import text_kinds
from pages import spies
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


def test_clicking_open_help_entry_opens_help(tools, project, kind):
    """IQT-14, TL-01, Testpad 330: clicking "Open Help" in the submenu does the
    same as Ctrl+H (confirmed live 2026-11-28 -- the entries aren't just
    a list)."""
    tools.open_submenu("Keyboard Shortcuts")
    tools.submenu_item("Open Help").click()
    project.expect_help_open(text_project=kind != "blocks")


def test_clicking_start_stop_entries_without_a_brain_does_nothing(tools, project, kind, site):
    """IQT-14, TL-02 / Testpad 330 + 409: with no Brain, the Start / Stop
    (/ Step) entries do nothing -- no dialog, project unchanged."""
    content = project.edit()
    for name, _ in site.shortcuts if kind == "blocks" else site.text_project_shortcuts:
        if name == "Open Help":
            continue
        tools.open_submenu("Keyboard Shortcuts")
        tools.submenu_item(name).click()
        project.page.wait_for_timeout(800)
        _expect_no_dialog(project)
        tools.close()
    project.expect_project("VEXcode Project", "Not Saving", content)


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


@text_kinds
def test_ctrl_h_in_the_code_opens_find_and_replace(vexcode, kind):
    """TL-07: with the cursor in the code, Ctrl+H opens the editor's Find &
    Replace (how it works now -- see TEST_CASES.md, Findings)."""
    vexcode.start_text_project(kind)
    vexcode.click_code_editor()
    _press(vexcode, "Control+h")
    expect(vexcode.page.locator(".find-widget.visible")).to_be_visible(timeout=5000)
    expect(vexcode.page.locator(".find-widget.visible .replace-part")).to_be_visible()


# --- Ctrl + O / Ctrl + S -----------------------------------------------------------

def _saved_file(vexcode, name: str) -> str:
    """Ctrl+S with this name typed in the save window."""
    file = vexcode.file_name(name)
    vexcode.files.next_save(file)
    _press(vexcode, "Control+s")
    vexcode.expect_saved_status("Saved")
    return file


def test_ctrl_o_asks_for_a_project_file(project, kind):
    """IQT-18, TL-06, Testpad 351-353/356: Ctrl+O on a saved project goes
    straight to the open window and opens the chosen file."""
    first = project.edit()
    file = _saved_file(project, "First")
    project.files.next_save(project.file_name("Second"))
    project.page.locator("#top_menu_file_button").click()
    project.page.locator("#file_menu_save_as_to_computer_option").click()
    project.expect_project("Second", "Saved", first)
    project.edit()                      # goes into Second only
    project.files.next_open(file)
    project.focus_project()
    _press(project, "Control+o")
    assert project.files.open_windows() == 1, "Ctrl+O didn't ask for a file"
    project.expect_project("First", "Saved", first)
    _expect_handled(project, "o")


def test_ctrl_o_with_unsaved_changes_asks_to_save_first(project):
    """IQT-17, TL-05, Testpad 354-355: a never-saved project with changes
    shows the "Save now?" prompt instead of opening straight away."""
    project.edit()
    _press(project, "Control+o")
    UnsavedChangesDialog(project.page).expect_visible()
    assert project.files.open_windows() == 0, "Asked for a file before the question was answered"


def test_ctrl_s_saves_a_new_project_through_the_save_dialog(project, kind):
    """IQT-19, TL-03, Testpad 357-361: on a new project Ctrl+S opens the save
    window with this project type's extension, and saves."""
    content = project.edit()
    file = _saved_file(project, "By Key")
    offered = project.files.save_windows()
    assert len(offered) == 1 and offered[0].endswith(project.file_name("")), offered
    project.expect_file(file, content)
    project.expect_project("By Key", "Saved", content)
    _expect_handled(project, "s")


def test_ctrl_s_on_a_saved_project_saves_without_a_dialog(project):
    """IQT-20, TL-04, Testpad 362: once saved, Ctrl+S writes the latest
    change into the same file -- no second save window."""
    project.edit()
    file = _saved_file(project, "By Key")
    content = project.edit()
    project.focus_project()
    _press(project, "Control+s")
    project.expect_file(file, content, 3)
    assert len(project.files.save_windows()) == 1, "Ctrl+S opened the save window again"


def test_ctrl_s_and_ctrl_o_with_focus_outside_the_project(project):
    """TL-12: Ctrl+S and Ctrl+O also work when the cursor isn't in the code /
    on the workspace."""
    content = project.edit()
    project.focus_outside_editors()
    file = _saved_file(project, "Outside")
    project.expect_file(file, content)
    project.focus_outside_editors()
    _press(project, "Control+o")
    assert project.files.open_windows() == 1, "Ctrl+O did nothing"


def test_ctrl_s_while_save_now_is_open(project):
    """TL-13: Ctrl+S while "Save now?" is showing opens the save window once
    and saves; the same project stays loaded."""
    content = project.edit()
    _press(project, "Control+o")
    question = UnsavedChangesDialog(project.page)
    question.expect_visible()
    file = _saved_file(project, "During Question")
    project.expect_file(file, content)
    assert len(project.files.save_windows()) == 1
    project.page.mouse.click(30, 850)           # closes the question
    expect(question.root).to_be_hidden(timeout=5000)
    project.expect_project("During Question", "Saved", content)
    assert project.files.open_windows() == 0


# --- Start / Stop / Step without a Brain ----------------------------------------------

def test_start_stop_shortcuts_without_a_brain_do_nothing(project, kind, site):
    """IQT-22, TL-02, Testpad 409: with no Brain/robot connected, Ctrl+Enter,
    Ctrl+E (and Ctrl+L on 123/GO Blocks) do nothing -- no dialog, project
    unchanged -- but VEXcode still handles the keys."""
    content = project.edit()
    keys = [("Control+Enter", "enter"), ("Control+e", "e")]
    if kind == "blocks" and site.has_step_shortcut:
        keys.append(("Control+l", "l"))
    for combo, key in keys:
        project.focus_project()
        _press(project, combo)
        _expect_no_dialog(project)
        _expect_handled(project, key)
    project.expect_project("VEXcode Project", "Not Saving", content)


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

@text_kinds
def test_text_project_lists_shortcuts_and_ctrl_h_opens_help(vexcode, page, site, kind):
    """IQT-27, IQT-28, IQT-29, Testpad 364-367/373/386-388: same shortcuts listed in a
    Python / C++ project, and Ctrl+H opens Help.

    With the cursor *inside* the code editor, Ctrl+H opens the editor's own
    Find & Replace instead (confirmed 2026-11-28) -- see TEST_CASES.md; so
    the key is pressed with focus outside the editor."""
    vexcode.start_text_project(kind)
    tools = ToolsMenu(page, site)
    rows = tools.open_submenu("Keyboard Shortcuts")
    assert [(r["label"], r["shortcut"]) for r in rows] == list(site.text_project_shortcuts)
    tools.close()
    vexcode.focus_outside_editors()
    _press(vexcode, "Control+h")
    vexcode.expect_help_open(text_project=True)
    _expect_handled(vexcode, "h")
