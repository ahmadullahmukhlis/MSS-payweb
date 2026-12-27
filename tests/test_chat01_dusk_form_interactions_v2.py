from unittest.mock import Mock
import pytest
from pyweb.dusk import Browser

@pytest.mark.parametrize("method,args", [("check",()),("uncheck",()),("press",("Enter",)),("hover",())])
def test_interactions(method,args):
    page=Mock()
    browser=Browser(page,"http://localhost",expect=Mock())
    assert getattr(browser,method)("#field",*args) is browser
    getattr(page.locator.return_value,method).assert_called_once_with(*args)

def test_hidden():
    page,expect=Mock(),Mock()
    browser=Browser(page,"http://localhost",expect=expect)
    assert browser.assert_hidden("#field") is browser
    expect.return_value.to_be_hidden.assert_called_once_with()
