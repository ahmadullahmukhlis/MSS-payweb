from pyweb.http_media_type_validation import is_json

def test_json_suffix():
    assert not is_json("application/+json")
    assert is_json("application/problem+json")
    assert is_json("application/json")
    assert not is_json("text/json")
