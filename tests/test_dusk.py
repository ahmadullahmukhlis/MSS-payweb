from unittest.mock import MagicMock
import pytest
from pyweb.dusk import Browser

def test_fluent_browser_contract():
    page = MagicMock()
    expect = MagicMock()
    browser = Browser(page, 'http://127.0.0.1:8000', expect=expect)
    assert browser.visit('/login').type('#email','a@example.org').click('#submit').assert_visible('#status').assert_text('#status','Ready').assert_path('/home') is browser
    page.goto.assert_called_once_with('http://127.0.0.1:8000/login', wait_until='domcontentloaded')
    page.locator.return_value.fill.assert_called_once_with('a@example.org')
    expect.return_value.to_have_text.assert_called_once_with('Ready')
    expect.return_value.to_have_url.assert_called_once_with('http://127.0.0.1:8000/home')
    with pytest.raises(ValueError):
        browser.visit('//evil.example')
