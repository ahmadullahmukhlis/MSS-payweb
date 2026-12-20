import pytest
from pyweb.http_content_length_policy import content_length
def test_length():
    assert content_length([]) is None
    assert content_length(["0"])==0
    assert content_length(["12"])==12
    with pytest.raises(ValueError): content_length(["1","1"])
    with pytest.raises(ValueError): content_length(["12"],maximum=10)
