import pytest
from unittest.mock import Mock
from pyweb.dusk_interactions import Scope
@pytest.fixture
def s():return Scope(Mock(),Mock())

def test_check(s):
    assert s.check('input') is s;s.root.locator.return_value.check.assert_called_once()

def test_uncheck(s):
    assert s.uncheck('input') is s;s.root.locator.return_value.uncheck.assert_called_once()

def test_press(s):
    s.press('input','Enter');s.root.locator.return_value.press.assert_called_once_with('Enter')

def test_select(s):
    s.select('select','x');s.root.locator.return_value.select_option.assert_called_once_with(value='x')

def test_hover(s):
    s.hover('a');s.root.locator.return_value.hover.assert_called_once()

def test_assert_visible(s):
    s.assert_visible('a');s.expect.return_value.to_be_visible.assert_called_once()

def test_assert_hidden(s):
    s.assert_hidden('a');s.expect.return_value.to_be_hidden.assert_called_once()

def test_assert_value(s):
    s.assert_value('input','a');s.expect.return_value.to_have_value.assert_called_once_with('a')

def test_assert_count(s):
    s.assert_count('li',3);s.expect.return_value.to_have_count.assert_called_once_with(3)

def test_within(s):
    assert s.within('div',lambda nested:nested.click('a')) is s
