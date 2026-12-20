import pytest
from pyweb.http_accept_language_parser import language_preferences

def test_languages():
    assert language_preferences("")==()
    assert language_preferences("ps-AF, en;q=0.5")==(("ps-af",1.0),("en",0.5))
    assert language_preferences("en;q=0.1, fa;q=0.9")==(("fa",0.9),("en",0.1))
    assert language_preferences("en;q=0, *;q=0.1")== (("*",0.1),)
    with pytest.raises(ValueError): language_preferences("en;q=2")
