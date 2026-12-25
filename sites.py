"""
Per-site settings for the Tools menu suite.

The tests and page objects are shared by every VEXcode web product -- the
Tools menu is built the same way on all of them. Only the *data* differs
(which items a product has, its keyboard shortcuts, Hardware entries,
expanded Logic categories, API Reference address...), and that data lives
here, one SiteConfig per product.

Every value below was recorded from the live sites on 2026-11-28
(V5/IQ/EXP 4.68.0.0, 123/GO 4.67.0.0) by opening each menu in a fresh
Blocks project. Re-check them when VEX ships a release that changes the
Tools menu; a test failing on a list mismatch prints both lists.
"""
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse

# The Logic categories that "Expand Logic Categories" adds -- identical on
# every product (it replaces the single "Logic" category with these).
LOGIC_SUBCATEGORIES = ("Control", "Timer", "Events", "Operators", "Variables", "My Blocks", "Comments")

STANDARD_SHORTCUTS = (("Start", "Ctrl + Enter"), ("Stop", "Ctrl + e"), ("Open Help", "Ctrl + h"))
STEP_SHORTCUTS = (("Start", "Ctrl + Enter"), ("Step", "Ctrl + l"), ("Stop", "Ctrl + e"), ("Open Help", "Ctrl + h"))


@dataclass(frozen=True)
class SiteConfig:
    key: str                       # short id: v5 / 123 / go / exp / iq
    product: str                   # page <title>, e.g. "VEXcode V5"
    project_extension: str         # Blocks project file extension (Ctrl+S save name)

    # Tools menu, top level, in a fresh Blocks project -- in order.
    tools_items: tuple
    # Tools menu in a Python / C++ project ("text" projects drop Theme,
    # Speech Settings and Expand Logic). Empty dict = no text projects.
    text_tools_items: dict = field(default_factory=dict)
    shortcuts: tuple = STANDARD_SHORTCUTS
    # Keyboard Shortcuts in a Python / C++ project, if different (GO's
    # Python has no Step -- confirmed 2026-11-30).
    text_shortcuts: Optional[tuple] = None
    # Help panel: V5/123/EXP show text ("Select a block to see more
    # information."); GO and IQ show the VEX API site in an iframe
    # (api.vex.com/vexcode/<product>/home/<blocks|python>/Help_Landing.html,
    # confirmed 2026-11-30).
    help_iframe: bool = False
    hardware_items: tuple = ()     # all disabled with no Brain connected
    api_reference_url: str = ""    # where Tools > API Reference opens (Gen 2 on IQ)
    drivers_url: Optional[str] = None

    # How to start a text project on this product (same flow as the File
    # menu suite): language dialog or straight into the only language, and
    # the "Select a Project Type" answer EXP asks for.
    language_dialog: bool = True
    project_type_choice: Optional[str] = None

    @property
    def text_project_shortcuts(self) -> tuple:
        return self.text_shortcuts or self.shortcuts

    @property
    def help_landing_base(self) -> str:
        """e.g. https://api.vex.com/vexcode/go/home/ (iframe Help only)."""
        return self.api_reference_url.replace("api.vex.com/", "api.vex.com/vexcode/")

    @property
    def text_languages(self) -> list:
        return list(self.text_tools_items)

    def hardware_for(self, kind: str) -> list:
        """The Hardware items of a new project of this type."""
        return [i for i in self.hardware_items if kind != "blocks" or i not in HARDWARE_AFTER_TEXT]

    def has_item(self, label: str) -> bool:
        return label in self.tools_items

    @property
    def has_step_shortcut(self) -> bool:
        return any(name == "Step" for name, _ in self.shortcuts)


# These appear only once a text project has been opened, and then stay, also
# in Blocks projects (confirmed on V5 4.68, 2026-12-25).
HARDWARE_AFTER_TEXT = ("Set Brain Name", "Set Team Number")
V5_HARDWARE = ("Reinstall Brain Firmware", "Reinstall Python System", "Set Brain Name", "Set Team Number",
               "Install Brain Beta Firmware")
IQ_EXP_HARDWARE = ("Reinstall Brain Firmware", "Reinstall Controller Firmware", "Reinstall Python System",
                   "Set Brain Name")
DRIVERS_URL = "https://link.vex.com/vex-iq2-exp-drivers"

SITES = {
    "codev5.vex.com": SiteConfig(
        key="v5",
        product="VEXcode V5",
        project_extension=".v5blocks",
        tools_items=("Theme", "Keyboard Shortcuts", "Speech Settings", "Hardware",
                     "Manage VEXcode Sounds", "API Reference (searchable)", "Expand Logic Categories"),
        text_tools_items={
            "python": ("Keyboard Shortcuts", "Hardware", "Manage VEXcode Sounds", "API Reference (searchable)"),
            "cpp": ("Keyboard Shortcuts", "Hardware", "Manage VEXcode Sounds", "API Reference (searchable)"),
        },
        hardware_items=V5_HARDWARE,
        api_reference_url="https://api.vex.com/v5/home/",
    ),
    "code123.vex.com": SiteConfig(
        key="123",
        product="VEXcode 123",
        project_extension=".123blocks",
        tools_items=("Theme", "Keyboard Shortcuts", "Speech Settings",
                     "API Reference (searchable)", "Expand Logic Categories"),
        shortcuts=STEP_SHORTCUTS,
        api_reference_url="https://api.vex.com/123/home/",
        language_dialog=False,
    ),
    "codego.vex.com": SiteConfig(
        key="go",
        product="VEXcode GO",
        project_extension=".goblocks",
        tools_items=("Theme", "Keyboard Shortcuts", "Speech Settings",
                     "API Reference (searchable)", "Expand Logic Categories"),
        text_tools_items={"python": ("Keyboard Shortcuts", "API Reference (searchable)")},
        shortcuts=STEP_SHORTCUTS,
        text_shortcuts=STANDARD_SHORTCUTS,
        help_iframe=True,
        api_reference_url="https://api.vex.com/go/home/",
        language_dialog=False,  # New Text Project goes straight to Python
    ),
    "codeexp.vex.com": SiteConfig(
        key="exp",
        product="VEXcode EXP",
        project_extension=".expblocks",
        tools_items=("Theme", "Keyboard Shortcuts", "Speech Settings", "Hardware", "Download Drivers",
                     "API Reference (searchable)", "Expand Logic Categories"),
        text_tools_items={
            "python": ("Keyboard Shortcuts", "Hardware", "Download Drivers", "API Reference (searchable)"),
            "cpp": ("Keyboard Shortcuts", "Hardware", "Download Drivers", "API Reference (searchable)"),
        },
        hardware_items=IQ_EXP_HARDWARE,
        api_reference_url="https://api.vex.com/exp/home/",
        drivers_url=DRIVERS_URL,
        project_type_choice="EXP Brain",
    ),
    "codeiq.vex.com": SiteConfig(
        key="iq",
        product="VEXcode IQ",
        project_extension=".iqblocks",
        tools_items=("Theme", "Keyboard Shortcuts", "Speech Settings", "Hardware", "Download Drivers",
                     "API Reference (searchable)", "Expand Logic Categories"),
        text_tools_items={
            "python": ("Keyboard Shortcuts", "Hardware", "Download Drivers", "API Reference (searchable)"),
            "cpp": ("Keyboard Shortcuts", "Hardware", "Download Drivers", "API Reference (searchable)"),
        },
        hardware_items=IQ_EXP_HARDWARE,
        help_iframe=True,
        api_reference_url="https://api.vex.com/iq2/home/",  # IQ opens as Gen 2 by default
        drivers_url=DRIVERS_URL,
    ),
}


def site_by_name(name: str) -> SiteConfig:
    """Look a site up by its short key ("v5", "123", "go", "exp", "iq")
    or its production host ("codev5.vex.com")."""
    name = name.strip().lower()
    for host, cfg in SITES.items():
        if name in (cfg.key, host):
            return cfg
    raise KeyError(f"Unknown site {name!r}. Use one of: {', '.join(c.key for c in SITES.values())}.")


def site_for_url(url: str, override: Optional[str] = None) -> SiteConfig:
    """Settings for the site at `url`. `override` (--site / VEX_SITE) names
    the product directly, for a test build whose URL doesn't show it;
    otherwise the product's production host or any subdomain of it
    (staging.codev5.vex.com) is recognised."""
    if override:
        return site_by_name(override)
    host = urlparse(url).hostname or ""
    for known, cfg in SITES.items():
        if host == known or host.endswith("." + known):
            return cfg
    keys = "|".join(c.key for c in SITES.values())
    raise KeyError(f"Can't tell which VEXcode product {host!r} is. For a test build, pass "
                   f"--site=<{keys}> (or set VEX_SITE).")
