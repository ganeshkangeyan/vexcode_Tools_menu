# VEXcode Tools Menu — Test Cases

Source: Testpad, IQ project, script 478 "Blockly Editor", lines 288–598,
checked against the live apps on 2026-11-28 (V5 / IQ / EXP 4.68.0.0,
123 / GO 4.67.0.0). "new" = on the live app but not in Testpad.

Scope agreed 2026-11-28: **web browser only**. Hardware actions, other
devices (iPad / Android / tablet / Mac / offline app) and anything that has
to be *heard* are tested manually.

**Project types.** The cases marked "Blocks, Python, C++" run in all three on
every product that has them (GO: no C++; 123: Blocks only). Choose with
`pytest --project=python`. Theme, Speech Settings, Expand Logic and Read Block
exist only in Blocks projects. Verified: the Python and C++
versions on V5, IQ, EXP and GO on 2026-12-24, the Blocks versions on V5 on
2026-12-25. Blocks on IQ, EXP, GO and 123 has not been run again yet.

## Tools menu on each product

| Item | V5 | IQ | EXP | 123 | GO |
|---|---|---|---|---|---|
| Theme › Standard / Classic | ✅ | ✅ | ✅ | ✅ | ✅ |
| Keyboard Shortcuts › Start / Stop / Open Help | ✅ | ✅ | ✅ | ✅ | ✅ |
| ↳ Step (Ctrl + l) | — | — | — | ✅ | ✅ |
| Speech Settings | ✅ | ✅ | ✅ | ✅ | ✅ |
| Hardware › (disabled without a Brain) | Brain FW, Python, Brain name, Team number, Beta FW | Brain FW, Controller FW, Python, Brain name | Brain FW, Controller FW, Python, Brain name | — | — |
| Download Drivers | — | ✅ | ✅ | — | — |
| Manage VEXcode Sounds | ✅ | — | — | — | — |
| API Reference (searchable) | ✅ | ✅ | ✅ | ✅ | ✅ |
| Expand / Collapse Logic Categories | ✅ | ✅ | ✅ | ✅ | ✅ |

In Python / C++ projects, Theme, Speech Settings and Expand Logic are not in the menu.

## Automated (this repo)

| ID | Case | Testpad | Test |
|---|---|---|---|
| TM-01 | Tools lists this product's items in order | new | `test_tools_menu.py::test_tools_menu_lists_items_in_order` |
| TM-02 | Menu closes on second click / outside click | new | `test_tools_menu_closes_*` |
| TM-03 | Only Theme, Keyboard Shortcuts, Hardware have `>` | 327, 366 | `test_only_theme_shortcuts_and_hardware_have_submenus` |
| TM-30 | Python / C++ project: no Speech Settings (or Theme, Expand Logic) | 472–482 | `test_text_project_tools_menu` |
| TM-04 | Theme › Standard, Classic | 291 ⚠️ | `test_theme.py::test_theme_submenu_offers_standard_and_classic` |
| IQT-07 | Fresh browser uses Standard | 295 | `test_fresh_browser_uses_standard_theme` |
| TM-05 | Classic applies; block colours change | 290–293 | `test_classic_theme_applies_and_changes_block_colours` |
| TM-06 | Classic kept when VEXcode is opened again | 294 | `test_classic_theme_kept_when_vexcode_reopened` |
| TM-07 | Back to Standard restores colours | new | `test_switching_back_to_standard_restores_colours` |
| TM-08 | Theme change keeps blocks, categories, toolbox blocks | 296–301, 312 | `test_theme_change_keeps_blocks_and_toolbox` |
| IQT-13 | Shortcuts submenu lists this product's shortcuts | 325–328 | `test_keyboard_shortcuts.py::test_shortcuts_submenu_lists_this_products_shortcuts` |
| IQT-14, TL-01 | Clicking "Open Help" opens Help (Blocks, Python, C++) | 330 | `test_clicking_open_help_entry_opens_help` |
| IQT-14, TL-02 | Clicking Start / Stop / Step without a Brain does nothing (Blocks, Python, C++) | 330, 409 | `test_clicking_start_stop_entries_without_a_brain_does_nothing` |
| IQT-15 | Ctrl + H opens Help | 334, 347–349 | `test_ctrl_h_opens_help` |
| IQT-16 | Ctrl + H with Help open keeps it open | 410 | `test_ctrl_h_when_help_is_open_keeps_it_open` |
| TL-07 | Ctrl + H with the cursor in the code opens Find & Replace (Python, C++) | 373 | `test_ctrl_h_in_the_code_opens_find_and_replace` |
| IQT-18, TL-06 | Ctrl + O on a saved project opens the chosen file (Blocks, Python, C++) | 351–353, 356 | `test_ctrl_o_asks_for_a_project_file` |
| IQT-17, TL-05 | Ctrl + O with unsaved changes → "Save now?" (Blocks, Python, C++) | 354–355 | `test_ctrl_o_with_unsaved_changes_asks_to_save_first` |
| IQT-19, TL-03 | Ctrl + S on a new project → save window, right file type, saved (Blocks, Python, C++) | 357–361 | `test_ctrl_s_saves_a_new_project_through_the_save_dialog` |
| IQT-20, TL-04 | Ctrl + S on a saved project → saved in the same file, no window (Blocks, Python, C++) | 362 | `test_ctrl_s_on_a_saved_project_saves_without_a_dialog` |
| TL-12 | Ctrl + S and Ctrl + O with the cursor outside the project (Blocks, Python, C++) | new | `test_ctrl_s_and_ctrl_o_with_focus_outside_the_project` |
| TL-13 | Ctrl + S while "Save now?" is open: saved once, the same project stays (Blocks, Python, C++) | new | `test_ctrl_s_while_save_now_is_open` |
| IQT-22, TL-02 | Ctrl + Enter / E / L without a Brain → nothing (Blocks, Python, C++) | 409 | `test_start_stop_shortcuts_without_a_brain_do_nothing` |
| IQT-21 | Shortcut names translated; shortcuts still work | 412–414 | `test_shortcut_names_translated_and_still_work_after_language_change` |
| IQT-27–29 | Python / C++: shortcuts listed; Ctrl + H from code editor | 364–367, 373, 386–388 | `test_text_project_lists_shortcuts_and_ctrl_h_opens_help` |
| IQT-31/32 | Speech dialog: bold Voices, sliders, green Test Voice, blue Done | 417–425, 445, 453 | `test_speech_settings.py::test_dialog_shows_voices_sliders_and_buttons` |
| IQT-34 | Pitch / Speed default 100% | 430, 437 | `test_pitch_and_speed_default_to_100_percent` |
| IQT-35 | Sliders go 50%–150% | 431, 438 | `test_slider_range_is_50_to_150_percent` |
| IQT-36 | Arrow keys change by 5% | 432–434, 439–441 | `test_arrow_keys_change_slider_by_5_percent` |
| IQT-33 | Voice names fit inside the dialog | 426–427 | `test_voice_names_fit_inside_the_dialog` |
| IQT-37 | Done keeps voice / pitch / speed | 428, 435, 442, 454 | `test_done_keeps_changed_settings` |
| IQT-38 | Settings kept when VEXcode is opened again | new | `test_changed_settings_kept_when_vexcode_reopened` |
| IQT-39 | Test Voice says the save hint with chosen settings | 444, 446 | `test_test_voice_speaks_save_hint_with_chosen_settings` |
| IQT-40 | Red Stop replaces Test Voice; Stop stops speech | 448–451 | `test_stop_replaces_test_voice_while_speaking_and_stops_it` |
| IQT-41 | Read Block reads the block; uses Speech Settings | 455–458 | `test_read_block_reads_the_block_aloud`, `test_read_block_uses_speech_settings` |
| IQT-43 | Read Block after language change reads translated text | 463–471 | `test_read_block_after_language_change_reads_translated_text` |
| IQT-48, TL-08 | Hardware items listed, disabled without a Brain (Blocks, Python, C++) | 495, 515, 534 | `test_hardware.py::test_hardware_items_listed_and_disabled_without_a_brain` |
| IQT-49, TL-08 | Clicking a disabled Hardware item does nothing (Blocks, Python, C++) | new | `test_clicking_a_disabled_hardware_item_does_nothing` |
| IQT-61, TL-09 | API Reference opens this product's docs in a new tab (Blocks, Python, C++) | 572–576 | `test_new_tab_items.py::test_api_reference_opens_product_docs_in_new_tab` |
| IQT-60, TL-10 | Download Drivers opens VEX's driver link (IQ, EXP) (Blocks, Python, C++) | 569–571 | `test_download_drivers_opens_vex_driver_link_in_new_tab` |
| IQT-63 | Expand replaces Logic with its 7 sub-categories | 578–579 ⚠️ | `test_logic_categories.py::test_expand_replaces_logic_with_its_subcategories` |
| IQT-65/69 | Menu item flips Expand ↔ Collapse | 581, 587 | `test_menu_item_flips_between_expand_and_collapse` |
| IQT-64 | Each expanded category jumps to its blocks | 580 | `test_clicking_each_expanded_category_jumps_to_it` |
| IQT-66/70 | Expand / Collapse keep every Logic block | 582, 588 | `test_expand_and_collapse_keep_every_logic_block` |
| IQT-67 | Collapse brings back one "Logic" category | 584–585 | `test_collapse_brings_back_single_logic_category` |
| IQT-68 | Clicking Logic jumps to the top of the Logic blocks | 586 | `test_clicking_logic_jumps_to_top_of_logic_blocks` |
| IQT-71 | Expanded state kept when VEXcode is opened again | new | `test_expanded_categories_kept_when_vexcode_reopened` |
| TM-20 | Manage Sounds dialog: default sound, empty row, Enable off | new (V5) | `test_manage_sounds.py::test_dialog_shows_default_sound_and_controls` |
| TM-21 | Enable + Save adds Sound category and play-sound block | new (V5) | `test_enabling_sounds_adds_sound_category_and_block` |
| TM-22 | Added sound can be picked in the play-sound block | new (V5) | `test_added_sound_can_be_picked_in_play_sound_block` |
| TM-23 | Delete disabled with one sound; deleting removes it | new (V5) | `test_delete_button_disabled_with_only_one_sound`, `test_deleting_a_sound_removes_it` |
| TM-24 | Cancel discards changes | new (V5) | `test_cancel_discards_changes` |
| TM-25 | Disabling sounds removes the Sound category | new (V5) | `test_disabling_sounds_removes_sound_category` |
| TM-26 | A sound with an empty field or a duplicate name can't be saved (message shown) | new (V5) | `test_incomplete_or_duplicate_sound_cannot_be_saved` |
| TL-11 | Switching sounds on adds the play-sound command to a text project (Python, C++) | new (V5) | `test_text_project_enabling_sounds_adds_command` |
| TL-14, TM-27 | The sounds are saved with the project and come back when it is opened (Blocks, Python, C++) | new (V5) | `test_sounds_are_saved_with_the_project` |
| TL-15 | Sounds: Cancel changes nothing; switching off removes the command (Python, C++) | new (V5) | `test_text_project_cancel_and_turn_off_sounds` |
| TL-16 | Sounds: add, rename, delete in a text project (Python, C++) | new (V5) | `test_text_project_add_rename_delete_sound` |
| TM-31 | Changing the voice keeps unsaved Pitch / Speed — **known issue, expected to fail** | 426–442 | `test_changing_voice_keeps_pitch_and_speed` |
| TM-32 | Test Voice previews unsaved Pitch / Speed — **known issue, expected to fail** | 444 | `test_test_voice_previews_unsaved_pitch_and_speed` |

## Not automated yet

| Case | Testpad | Why |
|---|---|---|
| myBlock / boolean / list / 2D list survive a theme change | 313–322 | Creating them goes through several dialogs; planned next |
| Read Block on a converted switch block | 459–462 | Planned next |
| IQ Gen 1 API Reference (`api.vex.com/iq1/home/`) | 573–574 | Needs switching the project to Gen 1 first |

## Manual

| Case | Testpad | Why |
|---|---|---|
| Start / Stop / Step running a project (Ctrl + Enter / E / L) | 332–333, 341–346, 408 | Needs a Brain / robot |
| All Hardware actions (firmware, Python reinstall, Brain name, team number) | 496–568 | Needs a Brain / Controller |
| Windows On-Screen Keyboard | 411 | A separate Windows app, outside the browser |
| Mac (Cmd) / tablets / Android / iPad / offline app | 402–406, 483–492, 598 | Other platforms |
| Actually hearing speech / sounds | 446, 458, 590–597 | A test can't hear; automated tests check what's sent to the speech engine |
| Chrome itself not opening History etc. on a real keyboard | — | Automated tests check VEXcode blocks the browser's action |

## Testpad corrections needed

| Line(s) | Testpad says | Live app |
|---|---|---|
| 291–311 | Theme › **High Contrast** (light blocks, black text, colour per category) | Theme › **Standard / Classic** |
| 336, 351–352, 390–391 | Ctrl + **0** (zero) | Ctrl + **O** |
| 574, 576 | "**EXP** API Documentation" (IQ cases) | IQ API documentation |
| 579 | Added categories include "**Time**" and "Switch" | "**Timer**"; Switch is there before expanding |
| 543–568 | Hardware › Set Brain Name / Set Team Number | Disabled without a Brain. In Blocks they are missing until a text project has been opened, then they stay |

## Findings to raise with VEX

| Finding | Detail |
|---|---|
| **Ctrl + H inside the code editor opens Find & Replace, not Help** | In a Python / C++ project, with the cursor in the code editor, Ctrl + H opens the editor's own Find & Replace bar. With focus anywhere else it opens Help, as listed in Tools › Keyboard Shortcuts. Testpad 373 / 386–388 expect Help. The automated test presses Ctrl + H outside the editor; decide whether the in-editor behaviour is intended. |
| Clicking "Open Help" in Tools › Keyboard Shortcuts opens Help | The submenu entries aren't only a list — Open Help works when clicked (Start / Stop do nothing without a Brain). Testpad 330 doesn't say what to expect. |
| **Picking a voice resets unsaved Pitch / Speed** | In Speech Settings, move the Pitch or Speed slider, then pick a different voice: both sliders jump back to their last saved values (100% by default), so the slider changes are lost. Picking the voice first, then the sliders, works. Confirmed 2026-11-28 on V5 4.68. Covered by `test_changing_voice_keeps_pitch_and_speed`, marked as a known issue (expected failure) until fixed. |
| **Test Voice ignores unsaved Pitch / Speed** | Test Voice uses the voice picked in the dialog, but the last *saved* Pitch / Speed — slider changes are only heard after Done and reopening. Testpad 444 expects to hear them before saving. Confirmed 2026-11-28 on V5 4.68. Covered by `test_test_voice_previews_unsaved_pitch_and_speed`, marked as a known issue. |
| **IQ C++ project: Help shows the Python help page** | On VEXcode IQ, Ctrl + H in a C++ project opens `api.vex.com/vexcode/iq2/home/python/Help_Landing.html` (the same page as a Python project). Confirmed 2026-11-30. The test accepts it for now; check whether a C++ help page should be shown. |
| **Hardware items missing in Blocks until a text project was opened** | After opening VEXcode V5, a Blocks project's Hardware menu has no Set Brain Name / Set Team Number. Open a Python project once and they appear, and they stay when you go back to Blocks. Confirmed 2026-12-25 on V5 4.68. |
| Help looks different on GO / IQ | V5, 123 and EXP show a short text ("Select a block to see more information."); GO and IQ show the VEX API site inside the Help panel. Not a bug as far as we know — the tests check each product's own style. |
