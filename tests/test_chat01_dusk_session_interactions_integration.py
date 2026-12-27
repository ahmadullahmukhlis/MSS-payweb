from unittest.mock import Mock,patch
import pytest
from pyweb.dusk import Browser,browser_session
from pyweb.dusk_interactions import InteractiveBrowser

def test_browser_session_exposes_interactions():
    pytest.importorskip("playwright.sync_api")
    with patch("playwright.sync_api.sync_playwright") as start:
        playwright=start.return_value.__enter__.return_value
        engine=playwright.chromium.launch.return_value
        context=engine.new_context.return_value
        with browser_session("http://localhost:8000") as browser:
            assert isinstance(browser,InteractiveBrowser)
            assert browser.wait_for("#ready") is browser
            assert browser.within("#form",lambda scope:scope.fill("#name","test")) is browser
        context.close.assert_called_once()
        engine.close.assert_called_once()

def test_navigation_and_forms():
    page,expect=Mock(),Mock()
    browser=Browser(page,"http://localhost:8000",expect=expect)
    assert browser.wait_for_path("/home") is browser
    page.wait_for_url.assert_called_once_with("http://localhost:8000/home",timeout=10000)
    with pytest.raises(ValueError):browser.wait_for_path("/home",timeout=True)
    assert browser.clear("#name").append("#name","abc") is browser
    page.locator.return_value.fill.assert_called_once_with("")
    page.locator.return_value.press_sequentially.assert_called_once_with("abc")
    assert browser.assert_empty("#name").assert_not_visible("#hidden") is browser
    expect.return_value.to_be_empty.assert_called_once()
    expect.return_value.not_to_be_visible.assert_called_once()

def test_style_assertions():
    page,expect=Mock(),Mock()
    browser=Browser(page,"http://localhost:8000",expect=expect)
    assert browser.assert_css("#x","color","red").assert_class("#x","a+b") is browser
    expect.return_value.to_have_css.assert_called_once_with("color","red")
    pattern=expect.return_value.to_have_class.call_args.args[0]
    assert pattern.search("first a+b last")
    assert not pattern.search("first aaab last")
    with pytest.raises(ValueError):browser.assert_class("#x","a b")
