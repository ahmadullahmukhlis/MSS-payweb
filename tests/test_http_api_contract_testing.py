import pytest
from pydantic import BaseModel,ValidationError
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.http_api_contract_testing import assert_response,assert_private_response

class Payload(BaseModel):
    id:int

def test_contract():
    app=FastAPI()
    @app.get("/")
    def route():return {"id":1}
    response=TestClient(app).get("/")
    assert assert_response(response,Payload).id==1
    with pytest.raises(AssertionError):assert_response(response,Payload,status=201)
    with pytest.raises(AssertionError):assert_private_response(response)
    response.headers["cache-control"]="private, no-store"
    assert_private_response(response)


def test_security_assertions_survive_python_optimization():
    import subprocess
    import sys
    from pathlib import Path

    code = """
import ast
from pathlib import Path
from types import SimpleNamespace
from pyweb.http_api_contract_testing import assert_private_response
from pyweb.testing_mapping_assertions import assert_absent_keys
from pyweb.testing_numeric_tolerance import assert_between
root = Path.cwd() / "src" / "pyweb"
for name in ("http_api_contract_testing", "http_api_error_contract_test",
             "http_service_fake_transport", "testing_mapping_assertions",
             "testing_numeric_tolerance", "testing_transaction_boundaries",
             "framework_transaction_queue_integration_tests"):
    tree = ast.parse((root / (name + ".py")).read_text(encoding="utf-8"))
    if any(isinstance(node, ast.Assert) for node in ast.walk(tree)):
        raise RuntimeError("Optimization-sensitive assertion: " + name)
checks = (
    lambda: assert_private_response(SimpleNamespace(headers={"cache-control": "public"})),
    lambda: assert_absent_keys({"secret": "fixture"}, ["secret"]),
    lambda: assert_between(5, 0, 1),
)
for check in checks:
    try:
        check()
    except AssertionError:
        continue
    raise RuntimeError("Expected invalid input to fail even under optimization")
"""
    result = subprocess.run([sys.executable, "-O", "-c", code],
                            cwd=Path(__file__).resolve().parents[1],
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
