from pyweb.http_methods import *

def test_parse_allow_header():
    assert parse_allow_header("GET, HEAD")==("GET","HEAD")

def test_method_union():
    assert method_union(["GET"],["get","POST"])==("GET","POST")

def test_unsafe_methods():
    assert unsafe_methods(["GET","POST"])==("POST",)

def test_non_idempotent_methods():
    assert non_idempotent_methods(["PUT","POST"])==("POST",)

def test_method_override():
    assert method_override("POST","patch")=="PATCH"

def test_method_policy_matrix():
    assert method_policy_matrix(["POST"])["POST"]["safe"] is False

def test_method_redirect_chain():
    assert method_redirect_chain("POST",[307,303])=="GET"

def test_method_missing():
    assert method_missing(["GET","POST"],["GET"])==("POST",)

def test_method_require_inventory():
    assert method_require_inventory(["GET"],["GET","HEAD"])==("GET","HEAD")

def test_response_body_policy():
    assert response_body_policy("HEAD",200,10)["body_allowed"] is False
