import pytest
from http import HTTPStatus
from pyweb import structured_errors as p
@pytest.fixture
def e(): return p.Problem(422,"Invalid","private",extensions={"errors":{"name":["Required"]},"trace":"secret"})

def test_problem_is_client_error(e):
    assert p.problem_is_client_error(e)

def test_problem_is_server_error(e):
    assert p.problem_is_server_error(p.internal_error())

def test_problem_with_type(e):
    assert p.problem_with_type(e,'https://example.com/problems/invalid').type.endswith('/invalid')

def test_problem_with_title(e):
    assert p.problem_with_title(e,'Invalid request').title=='Invalid request'

def test_problem_validation_fields(e):
    assert p.problem_validation_fields(e)=={'name':('Required',)}

def test_problem_select_fields(e):
    assert p.problem_select_fields(e,['missing']).extensions['errors']=={}

def test_problem_error_count(e):
    assert p.problem_error_count(e)==1

def test_problem_localize(e):
    assert p.problem_localize(e,str.upper).title=='INVALID'

def test_problem_public_validation(e):
    assert p.problem_public_validation(e,allowed_fields=['name']).as_dict()=={'status':422,'title':HTTPStatus(422).phrase,'type':'about:blank','errors':{'name':['Required']}}

def test_problem_correlation(e):
    assert p.problem_correlation(e,'abc-1').extensions['request_id']=='abc-1'
