import pytest
from pyweb.http_bearer_token_parser import parse_bearer
def test_bearer():
    assert parse_bearer("Bearer abc.def")=="abc.def"
    assert parse_bearer("bearer  abc==")=="abc=="
    with pytest.raises(ValueError): parse_bearer("Basic abc")
    with pytest.raises(ValueError): parse_bearer("Bearer a b")
    with pytest.raises(ValueError): parse_bearer("Bearer a\n")
