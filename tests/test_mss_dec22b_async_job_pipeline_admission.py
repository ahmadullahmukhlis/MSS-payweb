from pyweb import queue_handler_middleware_pipeline as m
import asyncio,pytest
def run(fn):return asyncio.run(fn)

def test_async_validate_payload_middleware():
    assert run(m.async_pipeline(lambda v:v,m.async_validate_payload_middleware(lambda v:v>0))(2))==2

def test_async_validate_result_middleware():
    assert run(m.async_pipeline(lambda v:v,m.async_validate_result_middleware(lambda v:v>0))(2))==2

def test_async_timeout_middleware():
    assert run(m.async_pipeline(lambda v:v,m.async_timeout_middleware(1))(2))==2

def test_async_finally_middleware():
    assert run(m.async_pipeline(lambda v:v,m.async_finally_middleware(lambda:None))(2))==2

def test_async_pipeline_bounded_outcomes():
    assert run(m.async_pipeline_bounded_outcomes(lambda v:v,[1]))[0]['result']==1

def test_pipeline_outcome_index():
    assert m.pipeline_outcome_index([{'index':0,'ok':True}])[0]['ok']

def test_pipeline_outcome_report():
    assert m.pipeline_outcome_report([{'index':0,'ok':True}])['succeeded']==1

def test_pipeline_outcome_require():
    assert m.pipeline_outcome_require([{'index':0,'ok':True}])['count']==1

def test_async_pipeline_require_batch():
    assert run(m.async_pipeline_require_batch(lambda v:v,[1,2]))==(1,2)

def test_async_admitted_pipeline():
    assert run(m.async_admitted_pipeline(lambda v:v,lambda v:True,lambda v:True)(2))==2

