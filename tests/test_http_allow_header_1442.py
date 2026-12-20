import pytest
from pyweb.http_allow_header import allow_header
def test_allow():
    assert allow_header([])==""
    assert allow_header(["POST","GET"])=="GET, POST"
    assert allow_header(["GET","GET"])=="GET"
    with pytest.raises(ValueError): allow_header(["GET\n"])
    with pytest.raises(TypeError): allow_header("GET")
