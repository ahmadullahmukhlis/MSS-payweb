import pytest
from pyweb.structured_errors import *

def test_bad_request():
    assert bad_request().status==400

def test_unauthorized():
    assert unauthorized().status==401

def test_forbidden():
    assert forbidden().status==403

def test_not_found():
    assert not_found().status==404

def test_conflict():
    assert conflict().status==409

def test_gone():
    assert gone().status==410

def test_validation_problem():
    assert validation_problem({'name':['required']}).as_dict()['errors']=={'name':['required']}

def test_too_many_requests():
    assert too_many_requests().status==429

def test_unavailable():
    assert unavailable().status==503

def test_internal_error():
    assert internal_error().detail==''

def test_problem_response():
    assert problem_response(not_found()).headers['content-type']=='application/problem+json'

def test_problem_from_status():
    assert problem_from_status(418).status==418
