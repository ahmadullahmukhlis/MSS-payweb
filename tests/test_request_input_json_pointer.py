import pytest
from pyweb.request_input import RequestInput

def test_pointer_escaping_and_arrays():
    source = RequestInput({"a/b": {"~": [None, {"x": 2}], "": 3}})
    assert source.json_pointer("/a~1b/~0/0") is None
    assert source.json_pointer("/a~1b/~0/1/x") == 2
    assert source.json_pointer("/a~1b/") == 3
    with pytest.raises(KeyError):source.json_pointer("/")
    copied = source.json_pointer("")
    copied["a/b"]["~"].clear()
    assert source.json_pointer("/a~1b/~0/1/x") == 2

@pytest.mark.parametrize("pointer", ["/a/01", "/a/-", "/a/2", "/missing"])
def test_missing_pointer(pointer):
    with pytest.raises(KeyError):
        RequestInput({"a": [0, 1]}).json_pointer(pointer)

@pytest.mark.parametrize("pointer", ["a", "/~2", "/~", 1, "/" * 129])
def test_invalid_pointer(pointer):
    with pytest.raises(ValueError):
        RequestInput({}).json_pointer(pointer)


def test_pointer_empty_root_field_admission():
    with pytest.raises(ValueError,match="Expected named input object"):
        RequestInput({"":3})
    source=RequestInput({"data":{"":3}})
    assert source.json_pointer("/data/")==3
