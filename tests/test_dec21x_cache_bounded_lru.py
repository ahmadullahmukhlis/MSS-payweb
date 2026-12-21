import pytest
from pyweb.cache_bounded_lru import ExpiringLRU
def store():
    time=[0];return ExpiringLRU(2,clock=lambda:time[0]),time
def test_put():
    c,_=store()
    with pytest.raises(ValueError):c.put("a",1,0)
def test_get():
    c,t=store();c.put("a",1,2);t[0]=2;assert c.get("a") is None
def test_ttl():
    c,t=store();c.put("a",1,3);t[0]=1;assert c.ttl("a")==2
def test_prune():
    c,t=store();c.put("a",1,1);t[0]=2;assert c.prune()==("a",)
def test_forget():
    c,_=store();c.put("a",1,2);assert c.forget("a")
def test_add():
    c,_=store();assert c.add("a",1,2) and not c.add("a",2,2)
def test_touch():
    c,t=store();c.put("a",1,2);t[0]=1;assert c.touch("a",5) and c.ttl("a")==5
def test_pull():
    c,_=store();c.put("a",1,2);assert c.pull("a")==1 and c.get("a") is None
def test_snapshot():
    c,_=store();c.put("a",1,2);assert c.snapshot()=={"a":1}
def test_remember():
    c,_=store();assert c.remember("a",lambda:3,2)==3 and c.remember("a",lambda:4,2)==3
