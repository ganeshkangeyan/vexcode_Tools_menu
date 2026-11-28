"""
Tools > Manage VEXcode Sounds (V5 only; not in Testpad -- these are TM-20..25
from the live-app survey, 2026-11-26).

The dialog lists sounds (Name + Sound File URL) with an empty row at the
bottom for adding one, an "Enable VEXcode Sounds?" checkbox and Cancel /
Save Sounds. Enabling + saving adds a "Sound" toolbox category with a
"play VEXcode sound [name]" block (type v5_sounds_play_sound) whose
dropdown lists the sound names. The delete button is disabled while only
one sound is left.

Added sounds use the app's own built-in sound file, so no external URL is
involved. Whether the sound list is saved inside the project (TM-27) isn't
covered yet.
"""
import pytest
from playwright.sync_api import expect

from pages.tools_menu_page import ManageSoundsDialog

pytestmark = [pytest.mark.sounds, pytest.mark.requires("item:Manage VEXcode Sounds")]

NEW_SOUND = "regression beep"


def _sound_block_options(vexcode):
    """Sound names offered by the toolbox's play-sound block, or None if
    there's no such block (sounds disabled)."""
    return vexcode.page.evaluate("""() => {
        const b = Blockly.getMainWorkspace().getFlyout().getWorkspace().getTopBlocks(false)
            .find(b => b.type === 'v5_sounds_play_sound');
        return b ? b.getField('SOUND').getOptions().map(o => o[0]) : null;
    }""")


def _wait_for_sound_category(vexcode, present: bool):
    """The toolbox updates a moment after Save Sounds."""
    vexcode.page.wait_for_function(
        """(present) => [...document.querySelectorAll('.blocklyToolboxCategory')]
            .some(c => c.innerText.trim() === 'Sound') === present""", arg=present, timeout=5000)


def _enable_and_save(dialog, vexcode):
    dialog.enable_checkbox.check()
    dialog.save()
    _wait_for_sound_category(vexcode, True)


def test_dialog_shows_default_sound_and_controls(tools):
    """TM-20."""
    dialog = tools.open_manage_sounds()
    assert dialog.rows() == [(ManageSoundsDialog.DEFAULT_SOUND, ManageSoundsDialog.BUILT_IN_SOUND_URL)]
    expect(dialog.name_inputs.last).to_have_value("")          # empty row for adding
    expect(dialog.enable_checkbox).not_to_be_checked()
    expect(dialog.cancel_button).to_be_visible()
    expect(dialog.save_button).to_be_visible()


def test_sounds_disabled_by_default_no_sound_category(vexcode):
    """TM-20: no Sound category until sounds are enabled."""
    assert "Sound" not in vexcode.toolbox_categories()
    assert _sound_block_options(vexcode) is None


def test_enabling_sounds_adds_sound_category_and_block(tools, vexcode):
    """TM-21."""
    _enable_and_save(tools.open_manage_sounds(), vexcode)
    assert vexcode.toolbox_categories()[0] == "Sound"
    assert _sound_block_options(vexcode) == [ManageSoundsDialog.DEFAULT_SOUND]


def test_added_sound_can_be_picked_in_play_sound_block(tools, vexcode):
    """TM-22: add a sound in the table, then pick it in the block."""
    dialog = tools.open_manage_sounds()
    dialog.add_sound(NEW_SOUND, ManageSoundsDialog.BUILT_IN_SOUND_URL)
    _enable_and_save(dialog, vexcode)
    assert _sound_block_options(vexcode) == [ManageSoundsDialog.DEFAULT_SOUND, NEW_SOUND]
    # pick it in the block's dropdown, like a user
    field = vexcode.page.locator(".blocklyFlyout .blocklyDraggable").filter(
        has_text="play VEXcode sound").locator(".blocklyDropdownText, .blocklyEditableText").first
    field.click()
    vexcode.page.locator(".blocklyDropDownDiv .goog-menuitem, .blocklyDropDownDiv .blocklyMenuItem").filter(
        has_text=NEW_SOUND).first.click()
    assert vexcode.page.evaluate("""() => Blockly.getMainWorkspace().getFlyout().getWorkspace()
        .getTopBlocks(false).find(b => b.type === 'v5_sounds_play_sound').getFieldValue('SOUND')""") == NEW_SOUND


def test_delete_button_disabled_with_only_one_sound(tools):
    """TM-23 (live behaviour): the last remaining sound can't be deleted."""
    dialog = tools.open_manage_sounds()
    expect(dialog.root.locator(".trashcan-button").first).to_be_disabled()


def test_deleting_a_sound_removes_it(tools, vexcode):
    """TM-23: with two sounds, delete the default one -- only the new one
    is left in the table and the block."""
    dialog = tools.open_manage_sounds()
    dialog.add_sound(NEW_SOUND, ManageSoundsDialog.BUILT_IN_SOUND_URL)
    dialog.delete_sound(ManageSoundsDialog.DEFAULT_SOUND)
    assert [n for n, _ in dialog.rows()] == [NEW_SOUND]
    _enable_and_save(dialog, vexcode)
    assert _sound_block_options(vexcode) == [NEW_SOUND]


def test_cancel_discards_changes(tools, vexcode):
    """TM-24."""
    dialog = tools.open_manage_sounds()
    dialog.add_sound(NEW_SOUND, ManageSoundsDialog.BUILT_IN_SOUND_URL)
    dialog.enable_checkbox.check()
    dialog.cancel()
    assert "Sound" not in vexcode.toolbox_categories()
    dialog = tools.open_manage_sounds()
    assert [n for n, _ in dialog.rows()] == [ManageSoundsDialog.DEFAULT_SOUND]
    expect(dialog.enable_checkbox).not_to_be_checked()


def test_disabling_sounds_removes_sound_category(tools, vexcode):
    """TM-25."""
    _enable_and_save(tools.open_manage_sounds(), vexcode)
    assert "Sound" in vexcode.toolbox_categories()
    dialog = tools.open_manage_sounds()
    dialog.enable_checkbox.uncheck()
    dialog.save()
    _wait_for_sound_category(vexcode, False)
    assert _sound_block_options(vexcode) is None


@pytest.mark.parametrize("name, url", [
    pytest.param(NEW_SOUND, "", id="name-without-url"),
    pytest.param(ManageSoundsDialog.DEFAULT_SOUND, ManageSoundsDialog.BUILT_IN_SOUND_URL, id="duplicate-name"),
])
def test_incomplete_or_duplicate_sound_cannot_be_saved(tools, vexcode, name, url):
    """TM-26: a sound with an empty field, or a name already used, isn't
    saved -- the dialog stays open with "To save, please ensure that all
    sound fields are filled and that sound names are unique" (confirmed
    2026-11-28)."""
    dialog = tools.open_manage_sounds()
    dialog.add_sound(name, url)
    dialog.enable_checkbox.check()
    dialog.save_button.click()
    expect(dialog.root).to_contain_text(ManageSoundsDialog.VALIDATION_MESSAGE, timeout=5000)
    expect(dialog.root).to_be_visible()
    assert "Sound" not in vexcode.toolbox_categories()
