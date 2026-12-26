import pytest
from pyweb.http_form_redirect import form_redirect_location,form_redirect_query

def test_encoded_budget():
    assert form_redirect_location("/items",[("q","سلام"),("q","a b")]).endswith("&q=a+b")
    with pytest.raises(ValueError):form_redirect_query([("q","é"*1024)]*2)
    with pytest.raises(ValueError):form_redirect_query([("q","x"*2049)])
    with pytest.raises(ValueError):form_redirect_query([("\ud800","x")])
    with pytest.raises(ValueError):form_redirect_query([("q","\ud800")])
