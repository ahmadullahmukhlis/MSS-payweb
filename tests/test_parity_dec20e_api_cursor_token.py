import pytest
from pyweb.api_cursor_token import CursorCodec

def test_cursor_context():
    secret=b"x"*32
    orders=CursorCodec(secret,context="orders")
    token=orders.encode([1,"name"])
    assert orders.decode(token)==[1,"name"]
    with pytest.raises(ValueError):CursorCodec(secret,context="users").decode(token)
    with pytest.raises(ValueError):CursorCodec(secret).decode(token)
