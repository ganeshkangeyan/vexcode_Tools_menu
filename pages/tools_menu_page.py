"""
Page objects for the VEXcode Tools menu -- the same on every product; what
each product has comes from SiteConfig (sites.py).

Structure (confirmed live 2026-11-28 on V5, 123, GO, EXP, IQ):
  - Tools button:   #dropdown_menu_settings_menu button
  - Menu list:      #settings_menu (class "active" while open), items are
                    direct children div.option > div.label; an item with a
                    submenu has <p>Name</p><span class="icon_submenu">></span>
  - Submenu:        .dropdownmenu_options.submenu.active, its own .option rows;
                    shortcut rows read "Start\\nCtrl + Enter"
  - Disabled item:  its .label has class "disabled" (Hardware with no Brain)
  - Submenus only open on a real mouse click (a script-dispatched click does
    nothing), which Playwright's click is.
"""
import re

from playwright.sync_api import Page, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from pages.base_page import BasePage
from sites import SiteConfig

_READ_ITEMS = """(sel) => [...document.querySelectorAll(sel)].map(o => {
    const l = o.querySelector('.label');
    const parts = o.innerText.split('\\n').map(s => s.trim()).filter(s => s && s !== '>');
    return {label: parts[0], shortcut: parts.slice(1).join(' '),
            submenu: !!l.querySelector('.icon_submenu'), disabled: /disabled/.test(l.className)};
})"""


class ToolsMenu(BasePage):
    def __init__(self, page: Page, site: SiteConfig):
        super().__init__(page)
        self.site = site

    @property
    def button(self):
        return self.page.locator("#dropdown_menu_settings_menu button")

    @property
    def menu(self):
        return self.page.locator("#settings_menu")

    @property
    def submenu(self):
        return self.page.locator(".dropdownmenu_options.submenu.active")

    def item(self, label: str):
        return self.menu.locator(":scope > .option").filter(
            has=self.page.locator(".label", has_text=re.compile(rf"^\s*{re.escape(label)}"))).first

    def is_open(self) -> bool:
        return "active" in (self.menu.get_attribute("class") or "")

    def expect_open(self):
        expect(self.menu).to_have_class(re.compile(r"\bactive\b"), timeout=5000)

    def expect_closed(self):
        expect(self.menu).not_to_have_class(re.compile(r"\bactive\b"), timeout=5000)

    def open(self):
        if not self.is_open():
            self.highlight_and_click(self.button, color="blue", pause_ms=200)
        self.expect_open()

    def close(self):
        if self.is_open():
            self.button.click()
        self.expect_closed()

    def items(self) -> list:
        """Top-level items, in order: [{label, submenu, disabled}, ...]."""
        self.open()
        return self.page.evaluate(_READ_ITEMS, "#settings_menu > .option")

    def labels(self) -> list:
        return [i["label"] for i in self.items()]

    def choose(self, label: str):
        """Tools > `label`. Retries once if the menu closed under the click
        (the late What's New popup can do that -- same as the File menu)."""
        self.open()
        try:
            self.highlight_and_click(self.item(label), timeout=10000)
        except PlaywrightTimeoutError:
            self.page.keyboard.press("Escape")
            self.open()
            self.highlight_and_click(self.item(label))

    def open_submenu(self, label: str) -> list:
        """Tools > `label` > ... and return its rows:
        [{label, shortcut, disabled}, ...]."""
        self.choose(label)
        expect(self.submenu).to_be_visible(timeout=5000)
        return self.page.evaluate(_READ_ITEMS, ".dropdownmenu_options.submenu.active .option")

    def submenu_item(self, label: str):
        return self.submenu.locator(".option").filter(
            has=self.page.locator(".label", has_text=re.compile(rf"^\s*{re.escape(label)}"))).first

    def choose_from_submenu(self, parent: str, label: str):
        self.open_submenu(parent)
        self.highlight_and_click(self.submenu_item(label))

    # --- Items that open something ---------------------------------------
    def open_speech_settings(self) -> "SpeechSettingsDialog":
        self.choose("Speech Settings")
        dialog = SpeechSettingsDialog(self.page)
        dialog.expect_visible()
        return dialog

    def open_manage_sounds(self) -> "ManageSoundsDialog":
        self.choose("Manage VEXcode Sounds")
        dialog = ManageSoundsDialog(self.page)
        dialog.expect_visible()
        return dialog

    def choose_opening_new_tab(self, label: str):
        """Tools > `label` where the item opens a new browser tab (API
        Reference, Download Drivers). Returns the new tab's first URL --
        captured at the moment it opens, before any redirect or Cloudflare
        check on that site changes it."""
        context = self.page.context
        urls = []
        with context.expect_page(timeout=15000) as info:
            self.choose(label)
        tab = info.value
        tab.wait_for_load_state("commit")
        urls.append(tab.url)
        tab.close()
        return urls[0]


class SpeechSettingsDialog(BasePage):
    """Tools > Speech Settings: Voices dropdown, Pitch and Speed sliders
    (0.5-1.5 in 0.05 steps, shown as 50%-150%), Test Voice / Stop, Done."""

    @property
    def root(self):
        return self.page.locator(".speech_settings_root")

    @property
    def title(self):
        return self.root.get_by_text("Speech Settings", exact=True)

    @property
    def voices_label(self):
        return self.root.get_by_text("Voices:", exact=True)

    @property
    def voice_select(self):
        return self.root.locator("select")

    @property
    def pitch_slider(self):
        return self.root.locator("input[type=range]").nth(0)

    @property
    def speed_slider(self):
        return self.root.locator("input[type=range]").nth(1)

    @property
    def test_voice_button(self):
        return self.root.get_by_role("button", name="Test Voice", exact=True)

    @property
    def stop_button(self):
        return self.root.get_by_role("button", name="Stop", exact=True)

    @property
    def done_button(self):
        return self.root.get_by_role("button", name="Done", exact=True)

    def expect_visible(self):
        expect(self.root).to_be_visible(timeout=5000)

    def percent(self, name: str) -> int:
        """The % label shown next to the Pitch / Speed slider."""
        text = self.root.inner_text()
        m = re.search(rf"{name}\s*(\d+)\s*%", text)
        assert m, f"No '{name} NN%' label in the Speech Settings dialog: {text!r}"
        return int(m.group(1))

    def voices(self) -> list:
        return [o.strip() for o in self.voice_select.locator("option").all_inner_texts()]

    def press_arrow(self, slider, key: str, times: int = 1):
        slider.focus()
        for _ in range(times):
            slider.press(key)

    def drag_to_end(self, slider, end: str):
        """Drag a slider's thumb all the way to the "min" or "max" end."""
        box = slider.bounding_box()
        y = box["y"] + box["height"] / 2
        start_x = box["x"] + box["width"] / 2
        end_x = box["x"] - 20 if end == "min" else box["x"] + box["width"] + 20
        self.page.mouse.move(start_x, y)
        self.page.mouse.down()
        self.page.mouse.move(end_x, y, steps=10)
        self.page.mouse.up()

    def done(self):
        self.done_button.click()
        expect(self.root).not_to_be_visible(timeout=5000)


class ManageSoundsDialog(BasePage):
    """V5 only: Tools > Manage VEXcode Sounds -- a Name / Sound File URL
    table (one empty row at the bottom for adding), "Enable VEXcode
    Sounds?" checkbox, Cancel / Save Sounds. The delete (trash) button is
    disabled while there's only one sound."""

    DEFAULT_SOUND = "game over"
    # The sound file the app itself ships for its default row.
    BUILT_IN_SOUND_URL = "static/sounds/mixkit-arcade-retro-game-over-213.wav"

    @property
    def root(self):
        # The table itself. (Its wrapper, which also holds the title, has the
        # class "v5sounds" too -- hence flex_column.)
        return self.page.locator(".v5sounds.flex_column")

    @property
    def name_inputs(self):
        return self.root.locator(".v5sound_name_input")

    @property
    def url_inputs(self):
        return self.root.locator(".v5sound_url_input")

    @property
    def enable_checkbox(self):
        return self.root.locator(".v5sound_checkbox")

    @property
    def save_button(self):
        return self.root.get_by_role("button", name="Save Sounds", exact=True)

    @property
    def cancel_button(self):
        return self.root.get_by_role("button", name="Cancel", exact=True)

    def expect_visible(self):
        expect(self.root).to_be_visible(timeout=5000)

    def rows(self) -> list:
        """(name, url) of every filled-in row."""
        names = [n.input_value() for n in self.name_inputs.all()]
        urls = [u.input_value() for u in self.url_inputs.all()]
        return [(n, u) for n, u in zip(names, urls) if n or u]

    VALIDATION_MESSAGE = "To save, please ensure that all sound fields are filled and that sound names are unique"

    def add_sound(self, name: str, url: str):
        """Fill the empty row at the bottom of the table. Typing in it adds a
        new empty row straight away (confirmed 2026-11-28), so the URL goes
        into the same row by position, not into "the last row"."""
        row = self.name_inputs.count() - 1
        self.name_inputs.nth(row).fill(name)
        if url:
            self.url_inputs.nth(row).fill(url)

    def delete_sound(self, name: str):
        idx = [n.input_value() for n in self.name_inputs.all()].index(name)
        self.root.locator(".trashcan-button").nth(idx).click()

    def save(self):
        self.save_button.click()
        expect(self.root).not_to_be_visible(timeout=5000)

    def cancel(self):
        self.cancel_button.click()
        expect(self.root).not_to_be_visible(timeout=5000)
