from pyweb import ai_usage_model_aggregation as m
from pyweb.ai_usage import CompletionResult
import pytest
rows=[CompletionResult('a','x',10,5,15),CompletionResult('b','y',3,2,5)]

def test_usage_model_count():
    assert m.usage_model_count(rows)==2

def test_usage_input_ratio():
    assert m.usage_input_ratio(rows).numerator==13 and m.usage_input_ratio(rows).denominator==20

def test_usage_model_shares():
    assert m.usage_model_shares(rows)=={'x':0.75,'y':0.25}

def test_usage_model_average():
    assert m.usage_model_average(rows)=={'x':15,'y':5}

def test_usage_require_models():
    assert m.usage_require_models(rows,['x','y'])['calls']==2

def test_usage_require_total_budget():
    assert m.usage_require_total_budget(rows,budget=20)['remaining']==0

def test_usage_require_model_budgets():
    assert m.usage_require_model_budgets(rows,{'x':15,'y':5})['x']['within_budget']

def test_usage_call_budget():
    assert m.usage_call_budget(rows,maximum_calls=2)['calls']==2

def test_usage_model_delta():
    assert m.usage_model_delta(rows[:1],rows)['y']['total_tokens']==5

def test_usage_audit_digest():
    assert len(m.usage_audit_digest(rows))==64
