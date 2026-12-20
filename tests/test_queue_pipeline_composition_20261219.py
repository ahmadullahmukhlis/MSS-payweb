import pytest
from pyweb import queue_handler_middleware_pipeline as m
def identity(p):return p

def test_validate_middleware():
    with pytest.raises(ValueError):m.validate_middleware([None])

def test_compose_pipeline():
    assert m.compose_pipeline(identity,lambda p,n:n(p+1))(1)==2

def test_extend_pipeline():
    assert m.extend_pipeline(m.compose_pipeline(identity),lambda p,n:n(p+1))(1)==2

def test_conditional_middleware():
    assert m.conditional_middleware(lambda p:False,lambda p,n:0)(2,identity)==2

def test_single_continuation():
    with pytest.raises(RuntimeError):m.single_continuation(lambda p,n:(n(p),n(p)))(1,identity)

def test_guarded_pipeline():
    assert m.guarded_pipeline(identity,lambda p,n:n(p))(3)==3

def test_authorize_middleware():
    with pytest.raises(PermissionError):m.authorize_middleware(lambda p:False)(1,identity)

def test_transform_middleware():
    assert m.transform_middleware(lambda p:p*2)(2,identity)==4

def test_result_middleware():
    assert m.result_middleware(lambda p:p+1)(2,identity)==3

def test_pipeline_report():
    assert m.pipeline_report(m.compose_pipeline(identity))["middleware_count"]==0
