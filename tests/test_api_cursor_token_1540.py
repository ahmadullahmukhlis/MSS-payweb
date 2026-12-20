import pytest
from pyweb.api_cursor_token import CursorCodec
def test_cursor():
    c=CursorCodec(b"x"*32)
    assert c.decode(c.encode([1,"a"]))==[1,"a"]
    assert c.decode(c.encode([]))==[]
    with pytest.raises(ValueError): CursorCodec(b"x")
    with pytest.raises(ValueError): c.decode("bad")
    with pytest.raises(ValueError): CursorCodec(b"y"*32).decode(c.encode([1]))
