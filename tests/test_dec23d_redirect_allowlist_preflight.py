from pyweb.security_redirect_origin_policy import *
import pytest
P=RedirectPolicy(["https://example.com"])

def test_redirect_origin_text():
    assert redirect_origin_text("https://EXAMPLE.com:443/x")=="https://example.com"

def test_redirect_origins():
    assert redirect_origins(P)==("https://example.com",)

def test_redirect_policy_union():
    assert len(redirect_origins(redirect_policy_union(P,RedirectPolicy(["https://other.com"]))))==2

def test_redirect_policy_intersection():
    assert redirect_origins(redirect_policy_intersection(P,P))==redirect_origins(P)

def test_redirect_allowed():
    assert not redirect_allowed(P,"https://evil.example/")

def test_redirect_require_path():
    assert redirect_require_path(P,"https://example.com/return",["/return"]).endswith("/return")

def test_redirect_require_query():
    assert redirect_require_query(P,"https://example.com/return?state=x",allowed=["state"],required=["state"]).endswith("state=x")

def test_redirect_callback():
    assert redirect_callback(P,"https://example.com/return",paths=["/return"]).endswith("/return")

def test_redirect_batch():
    assert redirect_batch(P,["https://example.com/x"])==("https://example.com/x",)

def test_redirect_policy_diff():
    assert redirect_policy_diff(P,P)=={"added":(),"removed":()}
