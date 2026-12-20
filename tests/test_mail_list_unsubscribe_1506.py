import pytest
from pyweb.mail_list_unsubscribe import unsubscribe_headers
def test_headers():
    u="https://example.org/unsubscribe?t=abc"
    assert unsubscribe_headers(u)=={"List-Unsubscribe":f"<{u}>"}
    assert unsubscribe_headers(u,one_click=True)["List-Unsubscribe-Post"]=="List-Unsubscribe=One-Click"
    with pytest.raises(ValueError): unsubscribe_headers("http://example.org/x")
    with pytest.raises(ValueError): unsubscribe_headers("https://example.org/x\n")
    with pytest.raises(ValueError): unsubscribe_headers("https://user@example.org/x")
