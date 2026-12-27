from unittest.mock import MagicMock
import pytest
from pyweb.dusk_interactions import Scope

@pytest.mark.parametrize("method,operation",[("double_click","dblclick"),("focus","focus")])
def test_interaction(method,operation):
    root=MagicMock()
    scope=Scope(root,MagicMock())
    assert getattr(scope,method)("#field") is scope
    root.locator.assert_called_once_with("#field")
    getattr(root.locator.return_value,operation).assert_called_once_with()

@pytest.mark.parametrize("method,operation",[("assert_enabled","to_be_enabled"),("assert_disabled","to_be_disabled"),("assert_checked","to_be_checked")])
def test_assertion(method,operation):
    root,expect=MagicMock(),MagicMock()
    scope=Scope(root,expect)
    assert getattr(scope,method)("#field") is scope
    expect.assert_called_once_with(root.locator.return_value)
    getattr(expect.return_value,operation).assert_called_once_with()
