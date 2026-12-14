from unittest.mock import MagicMock
import pytest
from pyweb.dusk_interactions import InteractiveBrowser
def test_fluent_scoped_interactions():
    page=MagicMock();expect=MagicMock();browser=InteractiveBrowser(page,"https://example.test",expect=expect)
    assert browser.check("#terms").assert_checked("#terms").wait_for("#ready").within("#dialog",lambda scope:scope.fill("input","hello").click("button")) is browser
    page.locator.return_value.check.assert_called_once()
    page.locator.return_value.locator.return_value.fill.assert_called_once_with("hello")
    with pytest.raises(ValueError):browser.wait_for("#ready",timeout=0)
    with pytest.raises(ValueError):browser.assert_count("div",True)
