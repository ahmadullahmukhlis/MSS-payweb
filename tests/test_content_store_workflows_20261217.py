import pytest
from pyweb import storage_content_addressed as m
import hashlib
def store():
    data={}
    return m.ContentStore(data.__setitem__,data.__getitem__)

def test_digest_for():
    assert store().digest_for(b"a")==hashlib.sha256(b"a").hexdigest()

def test_verify_content():
    assert not store().verify_content(b"a",hashlib.sha256(b"b").hexdigest())

def test_put_expected():
    s=store();d=s.digest_for(b"a");assert s.put_expected(b"a",d)==d

def test_put_text():
    s=store();assert s.get(s.put_text("é"))==b"\xc3\xa9"

def test_get_text():
    s=store();assert s.get_text(s.put_text("hi"))=="hi"

def test_metadata():
    s=store();assert s.metadata(s.put(b"a"))["bytes"]==1

def test_put_many():
    assert len(store().put_many([b"a",b"b"]))==2

def test_get_many():
    s=store();d=s.put(b"a");assert s.get_many([d,d])=={d:b"a"}

def test_copy_to():
    a=store();b=store();d=a.put(b"a");assert a.copy_to(d,b)==d and b.get(d)==b"a"

def test_with_budget():
    with pytest.raises(ValueError):store().with_budget(1).put(b"ab")
