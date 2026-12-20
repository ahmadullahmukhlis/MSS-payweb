from itertools import repeat
import pytest
from pyweb.http_content_length_policy import content_length

def test_content_length_inventory():
    assert content_length(["12"])==12
    assert content_length([]) is None
    with pytest.raises(ValueError):content_length(repeat("12"))
    with pytest.raises(ValueError):content_length("1")
