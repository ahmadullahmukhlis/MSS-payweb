import pytest
from pyweb import api_cursor_token as c
C=c.CursorCodec(b"x"*32)
def test_encode_named(): assert C.decode(C.encode_named({"id":1},["id"]))==[1]
def test_decode_named(): assert C.decode_named(C.encode([1,"a"]),["id","name"])=={"id":1,"name":"a"}
def test_record(): assert C.decode(C.encode_record({"id":1,"name":"x"},["id"]))==[1]
def test_length():
    assert C.decode_length(C.encode([1]),1)==[1]
    with pytest.raises(ValueError): C.decode_length(C.encode([1]),2)
def test_valid(): assert C.valid(C.encode([1])) and not C.valid("invalid")
def test_position(): assert c.cursor_position({"id":1},["id"])==(1,)
def test_after(): assert c.cursor_after({"id":2},[1],["id"]) and not c.cursor_after({"id":1},[1],["id"])
def test_page():
    assert c.cursor_page([{"id":1},{"id":2}],["id"],limit=1)=={"data":[{"id":1}],"has_more":True}
    with pytest.raises(ValueError): c.cursor_page([{"id":2},{"id":1}],["id"])
def test_next(): assert C.decode(c.cursor_next_token(C,{"data":[{"id":1}],"has_more":True},["id"]))==[1]
def test_response(): assert c.cursor_page_response(C,[{"id":1}],["id"])["next_cursor"] is None
