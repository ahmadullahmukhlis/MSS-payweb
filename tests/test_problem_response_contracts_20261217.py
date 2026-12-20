import pytest
from pyweb import http_problem_details as m
import json
def body(response):
    return json.loads(response.body)

def test_validation_problem():
    assert body(m.validation_problem({"email":["Required"]}))["errors"]=={"email":["Required"]}

def test_authentication_problem():
    assert m.authentication_problem().headers["www-authenticate"]=="Bearer"

def test_authorization_problem():
    assert m.authorization_problem().status_code==403

def test_missing_resource_problem():
    assert body(m.missing_resource_problem(instance="/items/1"))["instance"]=="/items/1"

def test_conflict_problem():
    assert body(m.conflict_problem("duplicate"))["code"]=="duplicate"

def test_precondition_problem():
    assert m.precondition_problem(required=True).status_code==428

def test_rate_limit_problem():
    assert m.rate_limit_problem(30).headers["retry-after"]=="30"

def test_service_unavailable_problem():
    assert m.service_unavailable_problem(5).status_code==503

def test_method_problem():
    assert m.method_problem(["GET","POST"]).headers["allow"]=="GET, POST"

def test_problem_with_trace():
    assert body(m.problem_with_trace(500,"Request failed","a"*32))["trace_id"]=="a"*32
