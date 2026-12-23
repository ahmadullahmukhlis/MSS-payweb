import pytest
from pyweb.vapor import *
C=LambdaConfig("App")
def test_runtime():
    assert lambda_runtime("python3.13")=="python3.13"
def test_uri():
    with pytest.raises(ValueError): lambda_code_uri("../other")
def test_handler():
    assert lambda_handler_name("app.handler")=="app.handler"
def test_environment():
    with pytest.raises(ValueError): lambda_environment({"APP_DEBUG":"true"})
def test_properties():
    assert lambda_properties(C,concurrency=2)["ReservedConcurrentExecutions"]==2
def test_manifest():
    assert lambda_profile_manifest(C,entrypoint="app.handler")["Resources"]["App"]["Properties"]["Handler"]=="app.handler"
def test_batch():
    assert len(lambda_manifest_batch([C,LambdaConfig("Other")])["Resources"])==2
def test_digest():
    assert len(lambda_manifest_digest(C))==64
def test_report():
    assert "secret" not in str(lambda_profile_report(C,environment={"KEY":"secret"}))
def test_changes():
    assert lambda_profile_changes(C,{},{"runtime":"python3.13"})==("Runtime",)
