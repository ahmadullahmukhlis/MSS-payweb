import pytest
from decimal import Decimal
from pyweb.ai_usage import CompletionResult
from pyweb.ai_completion_cost_estimate import TokenPrice,estimate_batch_cost
P={"a":TokenPrice("2","4"),"b":TokenPrice("1","1")}
def row(model="a",i=1000000,o=1000000): return CompletionResult("private text",model,i,o,i+o)
def test_input(): assert estimate_batch_cost([row(),row("b")],P)["input_cost"]==Decimal(3)
def test_output(): assert estimate_batch_cost([row(),row("b")],P)["output_cost"]==Decimal(5)
def test_total(): assert estimate_batch_cost([row(),row("b")],P)["total_cost"]==Decimal(8)
def test_model_calls(): assert estimate_batch_cost([row(),row()],P)["models"]["a"]["calls"]==2
def test_model_split(): assert estimate_batch_cost([row(),row("b")],P)["models"]["b"]["total_cost"]==2
def test_empty(): assert estimate_batch_cost([],P)["calls"]==0
def test_exact_budget(): assert estimate_batch_cost([row()],P,max_cost="6")["total_cost"]==6
def test_budget_over():
    with pytest.raises(ValueError): estimate_batch_cost([row()],P,max_cost="5.99")
def test_count_limit():
    with pytest.raises(ValueError): estimate_batch_cost([row(),row()],P,maximum=1)
def test_privacy(): assert "private text" not in repr(estimate_batch_cost([row()],P))
