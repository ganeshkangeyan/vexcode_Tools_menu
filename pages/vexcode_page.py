"""
General VEXcode page helpers the Tools menu tests need around the menu
itself: workspace clicks, starting a Python/C++ project, the save status,
the "Save now?" prompt, the Help panel and the Blocks toolbox.

The project-starting steps mirror the File menu suite (a separate repo) --
kept to the minimum the Tools tests use, so the two suites stay independent.
"""
import re

from playwright.sync_api import Page, expect

from pages.base_page import BasePage, wait_until
from pages.browser_files import BrowserFiles
from sites import SiteConfig

LANGUAGE_BUTTONS = {"python": "Python", "cpp": "C++"}


class UnsavedChangesDialog(BasePage):
    """'Your project was never saved. Save now?' -- Discard / Save."""
    MESSAGE_TEXT = "Your project was never saved. Save now?"

    @property
    def root(self):
        return self.page.locator(".prompt_window", has_text=self.MESSAGE_TEXT)

    def expect_visible(self):
        expect(self.root).to_be_visible(timeout=5000)

    def discard(self):
        self.root.get_by_role("button", name="Discard", exact=True).click()
        expect(self.root).not_to_be_visible(timeout=5000)


class VEXcodePage(BasePage):
    BOILERPLATE_HEADER = "VEXcode Generated Robot Configuration"

    def __init__(self, page: Page, site: SiteConfig):
        super().__init__(page)
        self.site = site
        self.kind = "blocks"
        self.files = BrowserFiles(page)

    def reopen(self):
        """Open VEXcode again in a new tab of the same browser profile (so
        settings kept in local storage carry over), close the old tab, and
        wait for the app. Use `self.page` afterwards -- it's the new tab.

        Why not page.reload(): confirmed 2026-11-28 that reloading in the
        same tab sends the automated browser to Cloudflare's "Performing
        security verification" page, which never completes. Opening VEXcode
        in a new tab is a normal navigation and loads fine, and it checks
        the same thing a refresh does -- VEXcode reading the saved settings
        when it starts."""
        from pages import spies
        url = self.page.url.split("#")[0]
        old, new = self.page, self.page.context.new_page()
        BrowserFiles.install(new)
        spies.install(new)
        new.goto(url, timeout=60000)
        old.close()
        self.page = new
        self.files = BrowserFiles(new)
        self.wait_until_loaded()
        self.close_startup_whats_new()
        self.page.wait_for_function("() => window.Blockly && Blockly.getMainWorkspace()", timeout=30000)

    def close_startup_whats_new(self):
        """Wait for the What's New popup a fresh browser always gets, and let
        the auto-close handler shut it, *before* the test starts.

        Why: it can appear many seconds after the app looks ready, and
        closing it mid-test also closes whatever the test had just opened
        (Tools menu, right-click menu) -- the main cause of the 2026-11-30
        all-product failures. VEXcode writes "<product>version" to local
        storage the moment it shows the popup (v5version, goversion, ...),
        so that key tells us it has been shown; in a reopened tab it's
        already there and nothing is shown."""
        try:
            self.page.wait_for_function(
                "() => Object.keys(localStorage).some(k => /version$/i.test(k))", timeout=30000)
        except Exception:
            return  # never shown on this product/version -- nothing to wait for
        expect(self.whats_new_popup).to_be_hidden(timeout=15000)   # the handler closes it
        self.page.wait_for_timeout(500)

    # --- Workspace -------------------------------------------------------
    @property
    def workspace(self):
        return self.page.locator(".blocklySvg").first

    @property
    def default_blocks_hat(self):
        # A fresh project has two overlapping "when started" hats -- see the
        # File menu suite; any one of them will do.
        return self.page.get_by_text("when started", exact=True).first

    def click_workspace(self):
        """Click an empty spot of the Blocks workspace (gives it keyboard
        focus)."""
        box = self.workspace.bounding_box()
        self.page.mouse.click(box["x"] + box["width"] * 0.75, box["y"] + box["height"] * 0.7)
        self.page.wait_for_timeout(300)

    def add_unsaved_blocks_change(self):
        """Duplicate the 'when started' hat (right-click > Duplicate) and drop
        the copy on the workspace -- an unsaved change on a Blocks project."""
        self.default_blocks_hat.click(button="right")
        self.page.locator(".blocklyMenuItem", has_text="Duplicate").first.click()
        # The copy follows the mouse until the next click. Click only once it
        # does: a click that comes too early leaves it on the mouse, and the
        # next click outside the workspace deletes it.
        box = self.workspace.bounding_box()
        x, y = box["x"] + box["width"] * 0.75, box["y"] + box["height"] * 0.7
        moving = self.page.locator(".blocklyDragging")

        def follows():
            self.page.mouse.move(x - 20, y - 20)
            self.page.mouse.move(x, y)
            return moving.count() > 0
        wait_until(follows, 5, "The duplicated block didn't follow the mouse")
        self.page.mouse.click(x, y)
        wait_until(lambda: moving.count() == 0, 5, "The duplicated block didn't drop")

    def top_block_count(self) -> int:
        return self.page.evaluate("() => Blockly.getMainWorkspace().getTopBlocks(false).length")

    # --- Toolbox ---------------------------------------------------------
    def toolbox_categories(self) -> list:
        """The category names, once they stopped changing: VEXcode redraws the
        list about 0.1 s after a click and shows raw names like
        "%{BKY_CATEGORY_EVENTS}" for a moment (confirmed 2026-12-25)."""
        names, same = None, 0
        for _ in range(50):
            now = self.page.evaluate("""() => [...new Set([...document.querySelectorAll('.blocklyToolboxCategory')]
                .map(c => c.innerText.trim()).filter(Boolean))]""")
            same = same + 1 if now == names and not any("%{" in n for n in now) else 0
            if same == 5:
                break
            names = now
            self.page.wait_for_timeout(100)
        return names

    def toolbox_category(self, name: str):
        return self.page.locator(".blocklyToolboxCategory").filter(has_text=name).first

    def flyout_block_types(self) -> list:
        """Types of every block offered in the toolbox (all categories)."""
        return self.page.evaluate("""() => {
            const f = Blockly.getMainWorkspace().getFlyout();
            return f.getWorkspace().getTopBlocks(false).map(b => b.type);
        }""")

    def flyout_scroll_y(self) -> float:
        return self.page.evaluate("() => Blockly.getMainWorkspace().getFlyout().getWorkspace().scrollY")

    # --- Theme -----------------------------------------------------------
    def workspace_theme(self) -> str:
        """Blockly's name for the active theme: "VEXcode" (Standard) or
        "OLD_THEME" (Classic) -- confirmed live 2026-11-26."""
        return self.page.evaluate("() => Blockly.getMainWorkspace().getTheme().name")

    def toolbox_block_colours(self) -> list:
        """Fill colour of every block in the toolbox, in order. (The yellow
        "when started" hat is the same in both themes, so the whole toolbox
        is compared rather than one block.)"""
        return self.page.evaluate("""() => Blockly.getMainWorkspace().getFlyout().getWorkspace()
            .getTopBlocks(false).map(b => getComputedStyle(b.getSvgRoot().querySelector('.blocklyPath')).fill)""")

    # --- Help panel (Ctrl + H) -------------------------------------------
    @property
    def help_panel(self):
        # .help_system_wrapper (V5/123/EXP) or .help_system_wrapper_aim (GO/IQ)
        return self.page.locator("[class*=help_system_wrapper]").first

    def expect_help_open(self, text_project: bool = False):
        """Text Help (V5/123/EXP): Blocks says "Select a block to see more
        information."; Python/C++ "Select the question mark icon next to a
        command..." (live 2026-11-28).

        Iframe Help (GO/IQ): the VEX API site's Help landing page for Blocks
        or for text. (IQ C++ loads the *python* landing page -- 2026-11-30,
        see TEST_CASES.md findings -- so text projects accept either.)"""
        expect(self.help_panel).to_be_visible(timeout=15000)
        if self.site.help_iframe:
            frame = self.help_panel.locator("iframe")
            expect(frame).to_be_visible(timeout=15000)
            kind = "(python|cpp)" if text_project else "blocks"
            expect(frame).to_have_attribute("src", re.compile(
                re.escape(self.site.help_landing_base) + kind + r"/Help_Landing\.html"))
        else:
            expect(self.help_panel).to_contain_text(
                "Select the question mark icon next to a command" if text_project
                else "Select a block to see more information.")

    def focus_outside_editors(self):
        """Give focus to the page itself, not the Blocks workspace or code
        editor (the save-status text is a harmless spot to click)."""
        self.saved_indicator.click()

    # --- Save status -----------------------------------------------------
    @property
    def saved_indicator(self):
        return self.page.locator(".project_saving_status")

    def expect_saved_status(self, status: str):
        expect(self.saved_indicator).to_have_text(status, timeout=10000)

    # --- Projects --------------------------------------------------------
    def _file_menu_item(self, text: str):
        self.page.get_by_text("File", exact=True).click()
        item = self.page.locator("#file_menu .option").filter(has_text=text).first
        expect(item).to_be_visible(timeout=5000)
        item.click()

    def start_text_project(self, language: str):
        """File > New Text Project in `language`, following this product's
        own steps (language dialog / straight in on GO / EXP's project
        type), then wait for the code editor."""
        self._file_menu_item("New Text Project")
        dialog = self.page.locator(".prompt_window")
        if self.site.language_dialog:
            expect(dialog.get_by_text("Select a Project Language")).to_be_visible(timeout=5000)
            dialog.get_by_role("button", name=LANGUAGE_BUTTONS[language], exact=True).click()
        if self.site.project_type_choice:
            dialog.get_by_role("button", name=self.site.project_type_choice, exact=True).click()
        expect(self.page.locator(".monaco-editor")).to_be_visible(timeout=15000)

    def start_new_project(self):
        """A new project of the same type (nothing unsaved)."""
        if self.kind != "blocks":
            self.start_text_project(self.kind)
        else:
            self._file_menu_item("New Blocks Project")
            if self.site.project_type_choice:
                self.page.locator(".prompt_window").get_by_role(
                    "button", name=self.site.project_type_choice, exact=True).click()
        wait_until(lambda: self.saved_indicator.inner_text().strip() == "Not Saving", 10, "No new project")

    def click_code_editor(self):
        self.page.locator(".monaco-editor .view-lines").first.click()

    # --- The current project, whatever its type ---------------------------
    def content(self):
        """The full code of a text project, or the list of blocks."""
        if self.kind == "blocks":
            return _blocks(self.page.evaluate(
                "() => Blockly.Xml.domToText(Blockly.Xml.workspaceToDom(Blockly.getMainWorkspace()))"))
        self.page.locator(".monaco-editor textarea.inputarea").first.focus()
        self.page.keyboard.press("Control+a")
        code = self.page.evaluate("""() => {
            const data = new DataTransfer();      // the editor's copy text, without the clipboard
            document.activeElement.dispatchEvent(
                new ClipboardEvent('copy', {clipboardData: data, bubbles: true, cancelable: true}));
            return data.getData('text/plain');
        }""")
        self.page.keyboard.press("Control+End")
        return _clean(code)

    def file_content(self, name: str):
        project = self.files.project(name)
        return _blocks(project["workspace"]) if project.get("mode") == "Blocks" else _clean(project["textContent"])

    def focus_project(self):
        """Put the keyboard in the code / on the Blocks workspace."""
        if self.kind == "blocks":
            self.click_workspace()
        else:
            self.click_code_editor()
            self.page.keyboard.press("Control+End")

    def edit(self):
        """One more "when started" block, or a new comment line. Returns the
        project's new content."""
        before = self.content()
        if self.kind == "blocks":
            self.add_unsaved_blocks_change()
        else:
            self.focus_project()
            self.page.keyboard.type("\n" + {"python": "# ", "cpp": "// "}[self.kind] + f"change {before.count('change ') + 1}")
        wait_until(lambda: self.content() != before, 5, "The change didn't appear")
        return self.content()

    def file_name(self, name: str) -> str:
        return name + self.site.project_extension.replace("blocks", self.kind)

    def project_name(self) -> str:
        return self.page.locator("input.for_name").input_value()

    def expect_project(self, name: str, status: str, content):
        """This project is open, with exactly this code / these blocks."""
        wait_until(lambda: (self.project_name(), self.saved_indicator.inner_text().strip()) == (name, status), 10,
                   lambda: f"Expected {name!r} / {status!r}, got {self.project_name()!r} / {self.saved_indicator.inner_text()!r}")
        wait_until(lambda: self.content() == content, 5, lambda: f"The project changed. Now: {self.content()!r}")

    def expect_file(self, file: str, content, timeout: float = 5):
        wait_until(lambda: self.files.read(file) and self.file_content(file) == content, timeout,
                   lambda: f"{file!r} doesn't hold the project. Files: {self.files.names()}")

    # --- Language --------------------------------------------------------
    def set_language(self, code: str):
        """Switch VEXcode's UI language (the globe icon's list), e.g. "es"."""
        self.page.locator(".language_selector select").select_option(code, force=True)
        # Most languages show a one-time notice ("...additional languages in
        # preview...") with a single OK button -- confirmed for Spanish
        # 2026-11-28 ("DE ACUERDO"). Close it so it doesn't cover the page.
        notice = self.page.locator(".vca_lightbox.active").filter(
            has_not=self.page.locator(self.WHATS_NEW_ROOT_SELECTOR))
        try:
            notice.locator("button").first.click(timeout=5000)
        except Exception:
            pass  # no notice for this language
        self.page.wait_for_timeout(1000)


def _clean(code: str) -> str:
    return code.replace("\r\n", "\n").replace("\u00a0", " ").strip()


def _blocks(workspace_xml: str) -> list:
    return re.findall(r'<(?:block|shadow) type="([^"]+)"', workspace_xml)
