import pytest
from starlette.responses import Response
from pyweb.http_cookie_prefix_policy import *
A="__Host-a";B="__Host-b"
def test_registry():
    with pytest.raises(ValueError):auth_cookie_registry([A,A])
def test_values():assert auth_cookie_registry_values([A+"=x"],[A,B])=={A:"x"}
def test_require():
    with pytest.raises(PermissionError):auth_cookie_registry_require([A+"=x"],[A,B])
def test_set():assert auth_cookie_set_many(Response(),{A:"x"}).headers["Cache-Control"]=="no-store"
def test_clear():assert "Max-Age=0" in auth_cookie_clear_many(Response(),[A]).headers["set-cookie"]
def test_rotate():assert len(auth_cookie_rotate(Response(),[A],{B:"y"}).headers.getlist("set-cookie"))==2
def test_dependency():assert callable(auth_cookie_registry_dependency([A]))
def test_single():
    with pytest.raises(PermissionError):auth_cookie_single_credential([A+"=x; "+B+"=y"],[A,B])
def test_report():assert auth_cookie_rotation_report([A],[B])["retired"]==(A,)
def test_matches():assert auth_cookie_registry_matches([A+"=x"],{A:"x"})
