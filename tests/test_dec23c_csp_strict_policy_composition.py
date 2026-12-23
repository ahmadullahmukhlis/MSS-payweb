from pyweb.security_content_security_policy_builder import *
import pytest
P={"default-src":["'none'"],"object-src":["'none'"],"frame-ancestors":["'none'"]}

def test_csp_directives():
    assert csp_directives(P)["default-src"]==("'none'",)

def test_csp_serialize():
    assert csp_serialize(P).startswith("default-src 'none'")

def test_csp_parse():
    assert csp_parse(csp_serialize(P))==csp_directives(P)

def test_csp_merge():
    assert "img-src" in csp_merge(P,{"img-src":["'self'"]})

def test_csp_replace():
    assert csp_replace(P,"default-src",["'self'"])["default-src"]==("'self'",)

def test_csp_require_restrictive():
    assert csp_require_restrictive(P)==csp_directives(P)

def test_csp_nonce():
    assert len(csp_nonce())==32

def test_csp_with_nonce():
    assert csp_with_nonce(P,"a"*32)["script-src"]==("'nonce-"+"a"*32+"'",)

def test_csp_headers():
    assert "Content-Security-Policy" in csp_headers(P)

def test_strict_csp_middleware():
    assert callable(strict_csp_middleware(lambda *a:None,P))
