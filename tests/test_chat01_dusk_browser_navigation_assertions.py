from unittest.mock import MagicMock
import pytest
from pyweb.dusk import Browser

@pytest.mark.parametrize("method,operation",[("back","go_back"),("forward","go_forward"),("refresh","reload")])
def test_navigation(method,operation):
    page=MagicMock()
    browser=Browser(page,"http://localhost",expect=MagicMock())
    assert getattr(browser,method)() is browser
    getattr(page,operation).assert_called_once_with(wait_until="domcontentloaded")

def test_assertions():
    page,expect=MagicMock(),MagicMock()
    browser=Browser(page,"http://localhost",expect=expect)
    assert browser.assert_title("Dashboard") is browser
    expect.return_value.to_have_title.assert_called_once_with("Dashboard")
    assert browser.assert_text_contains("#content","Hello") is browser
    expect.return_value.to_contain_text.assert_called_once_with("Hello")
