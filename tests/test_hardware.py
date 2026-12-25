"""
Tools > Hardware -- only what can be checked without hardware: the items
are listed and disabled when no Brain / Controller is connected.

Everything else in Testpad's Hardware section (lines 493-568: firmware
updates and downgrades, Reinstall Python System, Set Brain Name / Team
Number) needs a real Brain or Controller and is tested manually.
"""
import pytest

pytestmark = [pytest.mark.hardware, pytest.mark.requires("item:Hardware")]


def test_hardware_items_listed_and_disabled_without_a_brain(tools, project, site):
    """IQT-48, TL-08, Testpad 495/515/534."""
    rows = tools.open_submenu("Hardware")
    assert [r["label"] for r in rows] == site.hardware_for(project.kind)
    enabled = [r["label"] for r in rows if not r["disabled"]]
    assert not enabled, f"Enabled with no Brain connected: {enabled}"


def test_clicking_a_disabled_hardware_item_does_nothing(tools, project, site):
    """IQT-49, TL-08 (new): no dialog, no update."""
    for label in site.hardware_for(project.kind):
        tools.open_submenu("Hardware")
        tools.submenu_item(label).click(force=True)  # force: it's disabled on purpose
        project.page.wait_for_timeout(800)
        dialogs = project.page.locator(".prompt_window:visible")
        assert not dialogs.count(), f"{label!r} opened: {dialogs.first.inner_text()!r}"
        tools.close()
