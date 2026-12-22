import pytest
from types import SimpleNamespace as N
from contextlib import nullcontext
from pyweb.cache_atomic import *
V="a"*64
class Client:
    def eval(self,script,n,*args):
        return [V] if script==TAG_SNAPSHOT else 1
class T:
    _tags=("tag",)
    cache=N(client=Client(),hold=lambda *a:nullcontext())
    def _key(self,k):return k
    def get(self,k,default=None):return default
t=T()
def test_snapshot():assert tag_snapshot(t)==(V,)
def test_validate():
    with pytest.raises(ValueError):tag_snapshot_validate(t,["bad"])
def test_current():assert tag_snapshot_current(t,[V])
def test_encode():assert tag_value_encode({"a":1})=='{"a":1}'
def test_put():assert tag_put_if_current(t,"a",1,[V])
def test_load():assert tag_load_if_current(t,"a",lambda:1)=={"value":1,"hit":False,"stored":True}
def test_digest():assert len(tag_snapshot_digest(t,[V]))==64
def test_report():assert tag_snapshot_report(t,[V])["current"]
def test_require():
    with pytest.raises(RuntimeError):tag_require_snapshot(t,["b"*64])
def test_locked():assert tag_load_locked(t,"a",lambda:2)["value"]==2
