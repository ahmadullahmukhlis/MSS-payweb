from pyweb.security_route_authentication_audit import *
from fastapi import FastAPI,Depends
def authenticate(): return "user"
def app():
    a=FastAPI()
    @a.get("/private",dependencies=[Depends(authenticate)])
    def private(): return {}
    @a.get("/public")
    def public(): return {}
    return a

def test_authentication_inventory():
    assert ("GET","/private") in authentication_inventory(app())

def test_authentication_report():
    assert authentication_report(app(),authentication=[authenticate])["missing"]==(("GET","/public"),)

def test_require_route_authentication():
    assert require_route_authentication(app(),authentication=[authenticate],public=[("GET","/public")])["ready"]

def test_authentication_public_stale():
    assert authentication_public_stale(app(),[("GET","/old")])==(("GET","/old"),)

def test_require_exact_public_routes():
    assert require_exact_public_routes(app(),[("GET","/public")])

def test_authentication_missing_by_method():
    assert authentication_missing_by_method(app(),authentication=[authenticate])=={"GET":1}

def test_authentication_missing_under():
    assert authentication_missing_under(app(),"/public",authentication=[authenticate])==(("GET","/public"),)

def test_authentication_changes():
    assert authentication_changes({"missing":[]},{"missing":[("GET","/x")]})["new"]==(("GET","/x"),)

def test_authentication_require_regression_free():
    assert authentication_require_regression_free({"missing":[]},{"missing":[]})["new"]==()

def test_authentication_audit_gate():
    assert authentication_audit_gate(app(),authentication=[authenticate],public=[("GET","/public")])["ready"]
