from itertools import repeat
import pytest
from pyweb.http_methods import allow_header,method_allowed

def test_inventory():
    assert allow_header(["get","GET","post"])=="GET, POST"
    assert method_allowed("get",["GET"])
    with pytest.raises(ValueError):
        allow_header(repeat("GET"))
