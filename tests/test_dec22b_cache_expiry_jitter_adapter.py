import pytest
from pyweb.cache_expiry_jitter_adapter import *
class C:
    def put(self,*args):return True
J=JitteredCache(C(),spread=10)
def test_ttl():assert 50<=jitter_stable_ttl(J,"a",60)<=60
def test_plan():assert jitter_stable_plan(J,{"a":60})==jitter_stable_plan(J,{"a":60})
def test_put():assert jitter_stable_put(J,"a",1,1)==1
def test_batch():assert jitter_stable_batch(J,{"a":(1,1)})=={"a":1}
def test_hist():assert jitter_plan_histogram({"a":1,"b":1})=={1:2}
def test_peak():assert jitter_plan_peak({})==0
def test_report():assert jitter_plan_report({"a":1})["peak"]==1
def test_require():
    with pytest.raises(RuntimeError):jitter_plan_require_peak({"a":1,"b":1},1)
def test_refresh():assert jitter_refresh_candidates({"a":10,"b":100},now=5,created=0,within=5)==("a",)
def test_auth():
    with pytest.raises(PermissionError):jitter_authorized_batch(J,{"a":(1,1)},actor=None,authorize=lambda *_:True)
