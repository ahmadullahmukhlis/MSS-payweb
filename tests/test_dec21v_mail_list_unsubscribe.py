import pytest
from pyweb.mail_list_unsubscribe import *
URL="https://mail.example/unsubscribe?a=1"
def test_url():
    assert unsubscribe_url(URL)==URL
def test_origin():
    assert unsubscribe_origin(URL)==("https","mail.example",443)
def test_allowed():
    assert not unsubscribe_allowed(URL,["https://evil.example/"])
def test_require_origin():
    with pytest.raises(ValueError): unsubscribe_require_origin(URL,["https://other.example"])
def test_parse_header():
    assert unsubscribe_parse_header("<"+URL+">")==URL
def test_parse_post():
    assert unsubscribe_parse_post(None) is False
def test_read():
    assert unsubscribe_read_headers({"list-unsubscribe":"<"+URL+">"})["url"]==URL
def test_checked():
    assert "List-Unsubscribe-Post" in unsubscribe_checked_headers(URL,[URL],one_click=True)
def test_replace():
    assert "list-unsubscribe-post" not in unsubscribe_replace_headers({"list-unsubscribe-post":"bad"},URL)
def test_one_click():
    with pytest.raises(ValueError): unsubscribe_require_one_click(unsubscribe_headers(URL),[URL])
