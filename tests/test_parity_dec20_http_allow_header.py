from itertools import repeat
import pytest
from pyweb.http_allow_header import allow_header

def test_bounded_allow():
    assert allow_header(["POST","GET","GET"]) == "GET, POST"
    with pytest.raises(ValueError):
        allow_header(repeat("GET"))
