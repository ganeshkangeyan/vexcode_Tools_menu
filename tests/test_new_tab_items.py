"""
Tools items that open a new browser tab: API Reference (searchable) and
Download Drivers (IQ / EXP).

The test checks the address the new tab opens and that the VEXcode tab is
left as it was. It doesn't test the docs/download site itself (api.vex.com
also sits behind Cloudflare). Download Drivers opens VEX's driver link
(confirmed 2026-11-28) rather than downloading from VEXcode, so no file is
downloaded by the test.

IQ Gen 1 (api.vex.com/iq1/home/, Testpad 573-574) needs the project
switched to Gen 1 first -- not covered yet; IQ opens as Gen 2.
"""
import pytest


@pytest.mark.api_reference
@pytest.mark.requires("item:API Reference (searchable)")
def test_api_reference_opens_product_docs_in_new_tab(tools, project, site):
    """IQT-61, TL-09, Testpad 572-576: new tab on this product's API docs;
    the project stays as it was."""
    content = project.edit()
    url = tools.choose_opening_new_tab("API Reference")
    assert url.split("?")[0] == site.api_reference_url
    project.expect_project("VEXcode Project", "Not Saving", content)


@pytest.mark.drivers
@pytest.mark.requires("item:Download Drivers")
def test_download_drivers_opens_vex_driver_link_in_new_tab(tools, project, site):
    """IQT-60, TL-10, Testpad 569-571: VEX's driver link in a new tab; the
    project stays as it was."""
    content = project.edit()
    url = tools.choose_opening_new_tab("Download Drivers")
    assert url == site.drivers_url
    project.expect_project("VEXcode Project", "Not Saving", content)
