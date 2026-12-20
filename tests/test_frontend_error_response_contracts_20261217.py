import pytest
from pyweb import frontend_client_error_envelope as m
from fastapi import FastAPI
from fastapi.testclient import TestClient

def test_safe_source():
    assert m.safe_source(("secret","x"))=="request"

def test_safe_errors():
    assert m.safe_errors([{"loc":("body","password"),"input":"secret"}])==[{"source":"body","message":"Invalid input"}]

def test_validation_payload():
    assert m.validation_payload([])["errors"]==[]

def test_validation_response():
    assert m.validation_response([]).status_code==422

def test_error_payload():
    assert m.error_payload(500)=={"code":"internal_error"}

def test_safe_error_response():
    assert m.safe_error_response(403).headers["cache-control"]=="no-store"

def test_error_source_counts():
    assert m.error_source_counts([{"loc":["body"]}])=={"body":1}

def test_install_bounded_validation():
    a=FastAPI();assert m.install_bounded_validation(a) is a

def test_install_safe_status():
    a=FastAPI();m.install_safe_status(a,404);assert TestClient(a).get("/missing").json()=={"code":"not_found"}

def test_install_frontend_errors():
    a=FastAPI();assert m.install_frontend_errors(a) is a
