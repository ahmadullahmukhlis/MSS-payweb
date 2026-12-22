import pytest
from pyweb.frontend_api_contract_snapshot import *
def snap(security=None):
    row={"responses":{"200":{}},"parameters":[{"in":"query","name":"q","required":True}]}
    row["security"]=[{"token":[]}] if security is None else security
    return encode_snapshot({"openapi":"3.1.0","paths":{"/a":{"get":row}},"components":{}})
def test_inventory():assert ("GET","/a") in operation_inventory(snap())
def test_security():assert operation_security(snap(),"GET","/a")==[{"token":[]}]
def test_anonymous():assert operation_anonymous(snap([]),"GET","/a")
def test_security_report():assert operation_security_report(snap())=={("GET","/a"):False}
def test_require_auth():
    with pytest.raises(ValueError):require_authenticated_operations(snap([]),[("GET","/a")])
def test_codes():assert operation_response_codes(snap(),"GET","/a")==("200",)
def test_require_codes():
    with pytest.raises(ValueError):require_response_codes(snap(),"GET","/a",["404"])
def test_parameters():assert ("query","q") in operation_parameters(snap(),"GET","/a")
def test_required():assert operation_required_parameters(snap(),"GET","/a")==(("query","q"),)
def test_release():assert operation_release_report(snap(),snap([]))["newly_anonymous"]==(("GET","/a"),)
