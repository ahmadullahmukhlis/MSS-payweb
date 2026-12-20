import pytest
from pyweb.http_prefer_return import prefer_return
def test_prefer():
    assert prefer_return("") is None
    assert prefer_return("return=minimal")=="minimal"
    assert prefer_return("respond-async, RETURN=representation")=="representation"
    with pytest.raises(ValueError): prefer_return("return=other")
    with pytest.raises(ValueError): prefer_return("return=minimal, return=representation")
