import pytest
from pyweb.problem_extension_projection import public_problem

from pyweb.structured_errors import Problem

def run(extensions, **kwargs):
    options = dict(allowed=["code"])
    options.update(kwargs)
    return public_problem(Problem(400, "Bad Request", extensions=extensions), **options)

def test_allowlisted_scalar():
    assert run({'code': 'bad'}).as_dict()['code'] == 'bad'

def test_unknown_omitted():
    assert 'secret' not in run({'secret': 'x'}).as_dict()

def test_status_preserved():
    assert run({}).status == 400

def test_null_preserved():
    assert run({'code': None}).as_dict()['code'] is None

def test_nested_rejected():
    with pytest.raises(TypeError): run({'code': {'key': 'x'}})

def test_text_budget():
    with pytest.raises(ValueError): run({'code': 'é'}, max_text=1)

def test_finite_only():
    with pytest.raises(ValueError): run({'code': float('nan')})

def test_safe_integer():
    with pytest.raises(ValueError): run({'code': 2**60})

def test_policy_bound():
    with pytest.raises(ValueError): run({}, max_items=0)

def test_original_unchanged():
    p = Problem(400, 'Bad Request', extensions={'secret': 'x'})
    assert public_problem(p, allowed=[]).extensions == {}
    assert p.extensions == {'secret': 'x'}
