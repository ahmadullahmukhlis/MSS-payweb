import pytest
from pyweb.api_problem_details import ProblemDetails as P
def test_detail(): assert P(400,"Bad").with_detail("x").detail=="x"
def test_type(): assert P(400,"Bad").with_type("https://example.org/problems/bad").type=="https://example.org/problems/bad"
def test_client(): assert P(400,"Bad").is_client_error()
def test_server(): assert P(503,"Busy").is_server_error()
def test_status(): assert P.from_status(404).title=="Not Found"
def test_dict():
    assert P.from_dict({"status":400,"title":"Bad"})==P(400,"Bad")
    with pytest.raises(ValueError): P.from_dict({"status":400,"title":"Bad","extra":1})
def test_to_json():
    assert '"status":400' in P(400,"Bad").to_json()
    with pytest.raises(ValueError): P(400,"Bad").to_json(maximum=1)
def test_from_json(): assert P.from_json(P(400,"Bad").to_json())==P(400,"Bad")
def test_instance():
    assert P(400,"Bad").with_instance("/requests/1")["instance"]=="/requests/1"
    with pytest.raises(ValueError): P(400,"Bad").with_instance("a\nb")
def test_no_store(): assert P(400,"Bad").no_store_response().headers["cache-control"]=="no-store"
