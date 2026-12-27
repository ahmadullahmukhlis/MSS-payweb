from unittest.mock import Mock
import pytest
from pyweb.dusk import Browser

@pytest.mark.parametrize("method,expected,args",[
 ("assert_enabled","to_be_enabled",()),("assert_disabled","to_be_disabled",()),
 ("assert_checked","to_be_checked",()),("assert_unchecked","not_to_be_checked",()),
 ("assert_focused","to_be_focused",()),("assert_editable","to_be_editable",()),
 ("assert_count","to_have_count",(2,)),("assert_attribute","to_have_attribute",("aria-label","Save"))
])
def test_assertions(method,expected,args):
    page,expect=Mock(),Mock()
    browser=Browser(page,"http://localhost",expect=expect)
    assert getattr(browser,method)("#field",*args) is browser
    expect.assert_called_once_with(page.locator.return_value)
    getattr(expect.return_value,expected).assert_called_once_with(*args)

@pytest.mark.parametrize("method,expected",[("focus","focus"),("double_click","dblclick")])
def test_actions(method,expected):
    page=Mock()
    browser=Browser(page,"http://localhost",expect=Mock())
    assert getattr(browser,method)("#field") is browser
    getattr(page.locator.return_value,expected).assert_called_once_with()

@pytest.mark.parametrize("count",[-1,True,100001])
def test_invalid_count(count):
    page=Mock()
    with pytest.raises(ValueError):Browser(page,"http://localhost",expect=Mock()).assert_count("#field",count)
    page.locator.assert_not_called()
