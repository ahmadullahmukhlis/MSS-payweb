import pytest
from pyweb.api_cursor_token import ExpiringCursorCodec
KEYS={"old":b"a"*32,"new":b"b"*32}
def make(active="new",context="users"):
    t=[10];return ExpiringCursorCodec(KEYS,active=active,context=context,clock=lambda:t[0]),t
def test_now():
    c,t=make();t[0]=float("nan")
    with pytest.raises(ValueError):c.now()
def test_encode():
    c,_=make()
    with pytest.raises(ValueError):c.encode([1],ttl=0)
def test_inspect():
    c,_=make();assert c.inspect(c.encode([1]))["key"]=="new"
def test_decode():
    c,t=make();v=c.encode([1],ttl=2);t[0]=12
    with pytest.raises(ValueError):c.decode(v)
def test_remaining():
    c,t=make();v=c.encode([1],ttl=3);t[0]=11;assert c.remaining(v)==2
def test_valid():
    c,_=make();other,_=make(context="orders");assert not other.valid(c.encode([1]))
def test_named():
    c,_=make();assert c.decode(c.encode_named({"id":1},["id"]))==[1]
def test_decode_named():
    c,_=make();assert c.decode_named(c.encode([1]),["id"])=={"id":1}
def test_rotate():
    old,_=make("old");new,_=make();v=old.encode([1]);r=new.reissue(v)
    assert new.inspect(r)["key"]=="new" and new.inspect(r)["expires"]==old.inspect(v)["expires"]
def test_page():
    c,_=make();page=c.page([{"id":1},{"id":2}],["id"],limit=1)
    assert c.decode(page["next_cursor"])==[1]
