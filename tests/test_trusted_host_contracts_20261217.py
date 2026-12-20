import pytest
from pyweb import http_trusted_host_guard as m
class App:
    def add_middleware(self,cls,**kw):self.options=kw

def test_normalize_hostname():
    assert m.normalize_hostname("Example.COM")=="example.com"

def test_normalize_pattern():
    with pytest.raises(ValueError):m.normalize_pattern("*.com")

def test_normalize_hosts():
    assert m.normalize_hosts(["Example.com","example.com"])==("example.com",)

def test_host_matches():
    assert m.host_matches("a.example.com","*.example.com") and not m.host_matches("example.com","*.example.com")

def test_host_allowed():
    assert not m.host_allowed("evil-example.com",["*.example.com"])

def test_require_host():
    with pytest.raises(PermissionError):m.require_host("bad.com",["example.com"])

def test_host_report():
    assert m.host_report("a.example.com",["*.example.com"])["matches"]==("*.example.com",)

def test_host_changes():
    assert m.host_changes(["a.com"],["b.com"])["removed"]==("a.com",)

def test_install_strict_host_guard():
    a=App();assert m.install_strict_host_guard(a,["example.com"])==("example.com",) and a.options["www_redirect"] is False

def test_host_policy_report():
    assert m.host_policy_report(["a.com","*.b.com"])["count"]==2
