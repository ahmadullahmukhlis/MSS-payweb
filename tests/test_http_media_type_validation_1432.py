import pytest
from pyweb.http_media_type_validation import media_type,is_json
def test_media():
    assert media_type("Text/HTML; charset=utf-8")=="text/html"
    assert is_json("application/json")
    assert is_json("application/problem+json")
    assert not is_json("text/json")
    with pytest.raises(ValueError): media_type("text/*")
