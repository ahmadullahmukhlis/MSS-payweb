import pytest
from pyweb import event_subscription_patterns as s
def handler(v): return v+1
def test_intersection(): assert s.subscription_intersection("a.*","*.b")=="a.b"
def test_minimize(): assert s.subscription_minimize(["a.*","a.b"])==("a.*",)
def test_unmatched(): assert s.subscription_unmatched(["a.*"],["a.b","c.d"])==("c.d",)
def test_coverage(): assert s.subscription_coverage(["a.*","a.b"],["a.b"])=={"a.b":("a.b","a.*")}
def test_conflicts(): assert s.subscription_conflicts(["a.*","*.b"])==(("a.*","*.b"),)
def test_merge(): assert set(s.subscription_registry_merge({"a.*":handler},{"b.*":handler}))=={"a.*","b.*"}
def test_select(): assert s.subscription_registry_select({"a.*":handler},["a.*"])=={"a.*":handler}
def test_plan(): assert s.subscription_dispatch_plan({"a.*":handler},"a.b")==({"pattern":"a.*","specificity":1},)
def test_authorized():
    assert s.dispatch_authorized({"a.*":handler},"a.b",1,actor=1,authorize=lambda *a:True)==(("a.*",2),)
    with pytest.raises(PermissionError): s.dispatch_authorized({"a.*":handler},"a.b",1,actor=1,authorize=lambda *a:False)
def test_first(): assert s.dispatch_first_matching({"a.*":handler,"a.b":handler},"a.b",1)==("a.b",2)
