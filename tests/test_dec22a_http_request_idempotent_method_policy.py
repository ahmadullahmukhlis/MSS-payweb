import pytest
from pyweb.http_request_idempotent_method_policy import *
from pyweb.http_idempotency_fingerprint import envelope_v2
E=envelope_v2("POST","/a",{},principal="u",key="a")
O={"attempt":1,"elapsed":0,"body_replayable":True}
def test_policy():
    with pytest.raises(ValueError):retry_budget_policy(max_attempts=0)
def test_elapsed():assert retry_elapsed_budget(5,max_elapsed=10)==5
def test_same():assert retry_same_operation(E,E)
def test_contract():assert not retry_contract_decision("POST",body_replayable=True,provider_idempotency=True).allowed
def test_budget():assert not retry_budget_decision("GET",**{**O,"elapsed":30}).allowed
def test_report():assert retry_contract_report("GET",**O)["allowed"]
def test_require():
    with pytest.raises(PermissionError):retry_contract_require("POST",**O)
def test_status():assert retry_status_eligible(503) and not retry_status_eligible(400)
def test_response():assert not retry_response_decision("GET",400,**O).allowed
def test_execute():assert retry_contract_execute("GET",503,lambda:1,**O)==1
