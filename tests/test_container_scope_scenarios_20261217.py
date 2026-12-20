import pytest
import httpx
from pyweb import testing_request_scope_isolation as m
from unittest.mock import patch
from contextlib import contextmanager
class Fake:
    @contextmanager
    def scope(self):
        self.value=object();yield
    def resolve(self,k):return self.value

def test_validate_keys():
    with pytest.raises(ValueError):m.validate_keys(["a","a"])

def test_scope_snapshot():
    assert tuple(m.scope_snapshot(Fake(),["a"]))==("a",)

def test_assert_scope_stability():
    assert m.assert_scope_stability(Fake(),["a"])

def test_scope_samples():
    assert len(m.scope_samples(Fake(),["a"]))==3

def test_leaked_keys():
    a=object();assert m.leaked_keys([{"a":a},{"a":a}])==("a",)

def test_assert_isolated_keys():
    assert m.assert_isolated_keys(Fake(),["a"])

def test_scope_report():
    assert m.scope_report(Fake(),["a"])["leaked"]==()

def test_assert_same_across_scopes():
    with pytest.raises(AssertionError):m.assert_same_across_scopes(Fake(),"a")

def test_run_scoped():
    assert m.run_scoped(Fake(),lambda c:1)==1

def test_run_scope_scenarios():
    assert m.run_scope_scenarios(Fake(),[lambda c:1,lambda c:2])==(1,2)
