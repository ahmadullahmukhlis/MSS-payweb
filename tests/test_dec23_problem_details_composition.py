import json
import pytest
from pyweb import structured_errors as p


def test_problem_composition():
    original = p.bad_request("private")
    assert p.problem_with_detail(original, "changed").detail == "changed"
    assert original.detail == "private"
    instance = p.problem_with_instance(original, "/request/1")
    assert instance.instance == "/request/1"
    problem = p.problem_with_extensions(instance, {"code": "invalid", "secret": ["hidden"]})
    assert p.problem_without_extensions(problem, "secret").extensions == {"code": "invalid"}
    public = p.problem_public(problem, allowed_extensions=["code"])
    assert public.as_dict() == {"status": 400, "title": "Bad Request", "type": "about:blank", "code": "invalid"}
    assert p.problem_from_mapping(problem.as_dict()) == problem
    assert json.loads(p.problem_json(problem)) == problem.as_dict()
    response = p.bounded_problem_response(problem)
    assert response.status_code == 400
    assert response.headers["content-type"] == "application/problem+json"
    assert json.loads(response.body) == problem.as_dict()
    assert p.retryable_problem(p.unavailable())
    assert not p.retryable_problem(original)
    response = p.retry_problem_response(p.unavailable(), 30)
    assert response.status_code == 503
    assert response.headers["retry-after"] == "30"
    assert response.headers["cache-control"] == "no-store"
    with pytest.raises(ValueError):
        p.problem_with_extensions(original, {"status": 200})
    with pytest.raises(ValueError):
        p.problem_json(problem, maximum=2)
    with pytest.raises(ValueError):
        p.retry_problem_response(original, 30)
    with pytest.raises(ValueError):
        p.retry_problem_response(p.unavailable(), True)
