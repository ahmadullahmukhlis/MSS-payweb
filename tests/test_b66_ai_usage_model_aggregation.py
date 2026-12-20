
import pytest
from pyweb.ai_usage import CompletionResult
from pyweb.ai_usage_model_aggregation import aggregate_usage
def row(model="m",a=2,b=3): return CompletionResult("private",model,a,b,a+b)
def test_global_exact():
    assert aggregate_usage([row()],max_total_tokens=5)["total_tokens"]==5
def test_global_over():
    with pytest.raises(ValueError): aggregate_usage([row(),row("n")],max_total_tokens=9)
def test_model_exact():
    assert aggregate_usage([row(),row()],max_model_tokens=10)["calls"]==2
def test_model_over():
    with pytest.raises(ValueError): aggregate_usage([row(),row()],max_model_tokens=9)
def test_separate_budgets():
    assert aggregate_usage([row(),row("n")],max_model_tokens=5)["calls"]==2
def test_zero_budget():
    assert aggregate_usage([row(a=0,b=0)],max_total_tokens=0,max_model_tokens=0)["calls"]==1
@pytest.mark.parametrize("cap", [True,-1,10**13+1,1.5])
def test_invalid_ceiling(cap):
    with pytest.raises(ValueError): aggregate_usage([],max_total_tokens=cap)
