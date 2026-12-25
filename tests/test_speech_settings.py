"""
Tools > Speech Settings, Test Voice / Stop, and right-click > Read Block.

Audio can't be heard by a test, so speech is checked by what VEXcode asks
the browser to say (text, voice, pitch, speed) -- see pages/spies.py. The
speech really runs (muted), so Test Voice -> Stop behaves as for a user.
Someone should still listen once in a while (manual).

Voices come from the computer's operating system (this PC: 3 Microsoft
voices; a Linux Jenkins agent may have none), so no test expects a
particular voice name, and tests that need a voice skip without one.

Confirmed live 2026-11-28 on all five products: sliders 0.5-1.5 in 0.05
steps (50%-150%), default 100%; Test Voice says "To save a project, select
'Save to Your Device' inside the File Menu." and turns into a red Stop
button while speaking; Done saves to local storage
(vexSpeechSynthesisSettings).
"""
import re

import pytest
from playwright.sync_api import expect

from pages import spies
from pages.tools_menu_page import ToolsMenu

pytestmark = [pytest.mark.speech, pytest.mark.requires("item:Speech Settings")]

TEST_VOICE_TEXT = re.compile(r"To save a project, select .Save to Your Device. inside the File Menu\.")


def _wait_for_speech(page, n=1, timeout_ms=5000):
    page.wait_for_function(f"() => window.__vexSpoken.length >= {n}", timeout=timeout_ms)
    return spies.spoken(page)


@pytest.fixture
def needs_voice(vexcode):
    if not vexcode.page.evaluate("() => speechSynthesis.getVoices().length"):
        pytest.skip("This computer has no text-to-speech voices installed")


# --- The dialog ---------------------------------------------------------------------

def test_dialog_shows_voices_sliders_and_buttons(tools):
    """IQT-31, IQT-32, Testpad 417-425/445/453."""
    dialog = tools.open_speech_settings()
    expect(dialog.title).to_be_visible()
    expect(dialog.voices_label).to_be_visible()
    weight = dialog.voices_label.evaluate("e => parseInt(getComputedStyle(e).fontWeight)")
    assert weight >= 600, f"'Voices:' should be bold (font-weight {weight})"
    expect(dialog.voice_select).to_be_visible()
    expect(dialog.pitch_slider).to_be_visible()
    expect(dialog.speed_slider).to_be_visible()
    expect(dialog.test_voice_button).to_have_class(re.compile(r"\bdarkgreen\b"))   # green
    expect(dialog.done_button).to_have_class(re.compile(r"\bblue\b"))              # blue


def test_pitch_and_speed_default_to_100_percent(tools):
    """IQT-34, Testpad 430/437."""
    dialog = tools.open_speech_settings()
    assert dialog.percent("Pitch") == 100
    assert dialog.percent("Speed") == 100


@pytest.mark.parametrize("slider", ["Pitch", "Speed"])
def test_slider_range_is_50_to_150_percent(tools, slider):
    """IQT-35, Testpad 431/438: dragging to each end shows 50% and 150%."""
    dialog = tools.open_speech_settings()
    control = dialog.pitch_slider if slider == "Pitch" else dialog.speed_slider
    dialog.drag_to_end(control, "min")
    assert dialog.percent(slider) == 50
    dialog.drag_to_end(control, "max")
    assert dialog.percent(slider) == 150


@pytest.mark.parametrize("slider", ["Pitch", "Speed"])
def test_arrow_keys_change_slider_by_5_percent(tools, slider):
    """IQT-36, Testpad 432-434/439-441."""
    dialog = tools.open_speech_settings()
    control = dialog.pitch_slider if slider == "Pitch" else dialog.speed_slider
    dialog.press_arrow(control, "ArrowRight", 2)
    assert dialog.percent(slider) == 110
    dialog.press_arrow(control, "ArrowLeft", 4)
    assert dialog.percent(slider) == 90


def test_voice_names_fit_inside_the_dialog(tools, needs_voice):
    """IQT-33, Testpad 426-427: at least one voice, and the dropdown (with
    the longest voice name) stays inside the dialog."""
    dialog = tools.open_speech_settings()
    assert dialog.voices(), "No voices in the dropdown"
    sel, root = dialog.voice_select.bounding_box(), dialog.root.bounding_box()
    assert sel["x"] >= root["x"] and sel["x"] + sel["width"] <= root["x"] + root["width"], (
        "The Voices dropdown sticks out of the dialog")


# --- Saving the settings -------------------------------------------------------------------

@pytest.mark.xfail(strict=True, reason=(
    "Known VEXcode issue (found 2026-11-28, V5 4.68): picking a voice resets "
    "unsaved Pitch/Speed to the last saved values (100% by default). When VEX "
    "fixes it this test passes -- strict=True then reports it, so remove this marker."))
def test_changing_voice_keeps_pitch_and_speed(tools, needs_voice):
    """TM-31, Testpad 426-442: voice, pitch and speed are separate settings --
    changing the voice shouldn't undo slider changes."""
    dialog = tools.open_speech_settings()
    if len(dialog.voices()) < 2:
        pytest.skip("Needs at least two voices")
    dialog.press_arrow(dialog.pitch_slider, "ArrowRight", 2)
    dialog.press_arrow(dialog.speed_slider, "ArrowLeft", 3)
    dialog.voice_select.select_option(index=1)
    assert (dialog.percent("Pitch"), dialog.percent("Speed")) == (110, 85)


def _change_settings(dialog):
    """Pick the last voice, then Pitch 110% and Speed 85%. Voice first on
    purpose: picking a voice resets unsaved Pitch/Speed (known issue, see
    test_changing_voice_keeps_pitch_and_speed)."""
    voices = dialog.voices()
    voice = voices[-1] if voices else None
    if voice:
        dialog.voice_select.select_option(label=voice)
    dialog.press_arrow(dialog.pitch_slider, "ArrowRight", 2)   # 110%
    dialog.press_arrow(dialog.speed_slider, "ArrowLeft", 3)    # 85%
    return voice


def test_done_keeps_changed_settings(tools):
    """IQT-37, Testpad 428/435/442/454: change voice, pitch and speed,
    click Done, reopen -- the new values are shown."""
    dialog = tools.open_speech_settings()
    voice = _change_settings(dialog)
    dialog.done()
    dialog = tools.open_speech_settings()
    assert dialog.percent("Pitch") == 110
    assert dialog.percent("Speed") == 85
    if voice:
        assert dialog.voice_select.evaluate("s => s.options[s.selectedIndex].text") == voice


def test_changed_settings_kept_when_vexcode_reopened(tools, vexcode, page, site):
    """IQT-38 (new): settings survive opening VEXcode again (new tab --
    see VEXcodePage.reopen())."""
    dialog = tools.open_speech_settings()
    _change_settings(dialog)
    dialog.done()
    vexcode.reopen()
    dialog = ToolsMenu(vexcode.page, site).open_speech_settings()
    assert dialog.percent("Pitch") == 110
    assert dialog.percent("Speed") == 85


# --- Test Voice / Stop ---------------------------------------------------------------------

@pytest.mark.xfail(strict=True, reason=(
    "Known VEXcode issue (found 2026-11-28, V5 4.68): Test Voice uses the chosen "
    "voice but the last *saved* Pitch/Speed -- slider changes are only heard "
    "after Done. When fixed this passes; strict=True reports it, remove this marker."))
def test_test_voice_previews_unsaved_pitch_and_speed(tools, vexcode, needs_voice):
    """TM-32, Testpad 444: "set the pitch and speed, then click Test Voice"."""
    dialog = tools.open_speech_settings()
    _change_settings(dialog)
    dialog.test_voice_button.click()
    said = _wait_for_speech(vexcode.page)[-1]
    assert (said["pitch"], said["rate"]) == (pytest.approx(1.1), pytest.approx(0.85))


def test_test_voice_speaks_save_hint_with_chosen_settings(tools, vexcode, needs_voice):
    """IQT-39, Testpad 444/446: Test Voice says the save hint using the
    voice, pitch and speed. Saved (Done) first -- see the known issue above."""
    dialog = tools.open_speech_settings()
    voice = _change_settings(dialog)
    dialog.done()
    dialog = tools.open_speech_settings()
    dialog.test_voice_button.click()
    said = _wait_for_speech(vexcode.page)[-1]
    assert TEST_VOICE_TEXT.search(said["text"]), f"Unexpected sentence: {said['text']!r}"
    assert said["pitch"] == pytest.approx(1.1)
    assert said["rate"] == pytest.approx(0.85)
    if voice:
        assert said["voice"] == voice


def test_stop_replaces_test_voice_while_speaking_and_stops_it(tools, vexcode, needs_voice):
    """IQT-40, Testpad 448-451: while speaking, Test Voice becomes a red
    Stop button; Stop cancels the speech and Test Voice comes back."""
    dialog = tools.open_speech_settings()
    dialog.press_arrow(dialog.speed_slider, "ArrowLeft", 10)  # slowest, so it's still talking
    dialog.test_voice_button.click()
    expect(dialog.stop_button).to_be_visible(timeout=3000)
    expect(dialog.stop_button).to_have_class(re.compile(r"\bred\b"))
    expect(dialog.test_voice_button).to_have_count(0)
    dialog.stop_button.click()
    assert spies.speech_cancels(vexcode.page) >= 1, "Stop didn't stop the speech"
    expect(dialog.test_voice_button).to_be_visible(timeout=3000)


# --- Read Block -----------------------------------------------------------------------------

def _read_block(vexcode, block, english: bool = True):
    """Right-click > Read Block. Picked as the menu's last item, not by
    name: the menu is translated in other languages (V5 2026-11-28 order:
    Duplicate, Disable, Delete, Block Help, Convert to Switch, Read Block)."""
    block.click(button="right")
    items = vexcode.page.locator(".blocklyContextMenu .blocklyMenuItem")
    expect(items.last).to_be_visible(timeout=5000)
    if english:
        expect(items.last).to_have_text("Read Block")
    items.last.click()
    return _wait_for_speech(vexcode.page)[-1]


def test_read_block_reads_the_block_aloud(vexcode, needs_voice):
    """IQT-41, Testpad 455-458 (with the default 'when started' block)."""
    said = _read_block(vexcode, vexcode.default_blocks_hat)
    assert said["text"].strip().lower() == "when started"


def test_read_block_uses_speech_settings(tools, vexcode, needs_voice):
    """IQT-41, Testpad 458: read in the voice/pitch/speed from Speech Settings."""
    dialog = tools.open_speech_settings()
    voice = _change_settings(dialog)
    dialog.done()
    said = _read_block(vexcode, vexcode.default_blocks_hat)
    assert said["pitch"] == pytest.approx(1.1)
    assert said["rate"] == pytest.approx(0.85)
    if voice:
        assert said["voice"] == voice


def test_read_block_after_language_change_reads_translated_text(vexcode, needs_voice):
    """IQT-43, Testpad 463-471: after switching VEXcode to Spanish, Read
    Block reads the block's Spanish text."""
    vexcode.set_language("es")
    block_id = vexcode.page.evaluate("() => Blockly.getMainWorkspace().getTopBlocks(false)[0].id")
    hat = vexcode.page.locator(f'.blocklyWorkspace [data-id="{block_id}"] .blocklyText').first
    shown = hat.text_content().strip()
    assert shown.lower() != "when started", "Block wasn't translated"
    said = _read_block(vexcode, hat, english=False)   # menu says "Bloque de lectura"
    # Blockly draws spaces as non-breaking spaces; compare words only
    assert said["text"].lower().split() == shown.lower().split()
