from unittest.mock import MagicMock
import pytest
from pyweb.dusk_interactions import InteractiveBrowser

@pytest.fixture
def browser():
    return InteractiveBrowser(MagicMock(),"https://example.test",expect=MagicMock())

@pytest.mark.parametrize("operation,method",[
    ("double_click","dblclick"),("focus","focus"),("blur","blur"),
    ("scroll_into_view","scroll_into_view_if_needed")])
def test_interactions(browser,operation,method):
    assert getattr(browser,operation)("#field") is browser
    browser.page.locator.assert_called_once_with("#field")
    getattr(browser.page.locator.return_value,method).assert_called_once_with()

@pytest.mark.parametrize("operation,method",[
    ("assert_enabled","to_be_enabled"),("assert_disabled","to_be_disabled"),
    ("assert_focused","to_be_focused"),("assert_editable","to_be_editable"),
    ("assert_accessible_name","to_have_accessible_name"),
    ("assert_accessible_description","to_have_accessible_description")])
def test_assertions(browser,operation,method):
    args=("Label",) if operation.startswith("assert_accessible") else ()
    assert getattr(browser,operation)("#field",*args) is browser
    browser.expect.assert_called_once_with(browser.page.locator.return_value)
    getattr(browser.expect.return_value,method).assert_called_once_with(*args)

def test_async_scope_rejected(browser):
    async def work(scope):pytest.fail("Unexpected asynchronous callback")
    with pytest.raises(TypeError):browser.within("#form",work)

def test_invalid_accessible_text(browser):
    with pytest.raises(TypeError):browser.assert_accessible_name("#field",None)
    with pytest.raises(TypeError):browser.assert_accessible_description("#field",1)
    browser.expect.assert_not_called()
