import pytest
from pyweb.ai_usage import CompletionResult
from pyweb.ai_usage_model_aggregation import aggregate_usage
def row(model='m',a=2,b=3,total=None): return CompletionResult('private content',model,a,b,a+b if total is None else total)

def test_empty():
    assert aggregate_usage([])=={'models':{},'calls':0,'total_tokens':0}

def test_call_count():
    assert aggregate_usage([row(),row()])['models']['m']['calls']==2

def test_input_sum():
    assert aggregate_usage([row(),row(a=7)])['models']['m']['input_tokens']==9

def test_output_sum():
    assert aggregate_usage([row(),row(b=7)])['models']['m']['output_tokens']==10

def test_model_separation():
    assert set(aggregate_usage([row(),row('n')])['models'])=={'m','n'}

def test_global_total():
    assert aggregate_usage([row(),row('n')])['total_tokens']==10

def test_privacy():
    assert 'private content' not in repr(aggregate_usage([row()]))

def test_invalid_total():
    with pytest.raises(ValueError): aggregate_usage([row(total=1)])

def test_record_budget():
    with pytest.raises(ValueError): aggregate_usage([row(),row()],maximum=1)

def test_model_budget():
    with pytest.raises(ValueError): aggregate_usage([row(),row('n')],max_models=1)
