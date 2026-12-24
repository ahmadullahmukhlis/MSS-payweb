import pytest
from pyweb.pennant_multi_guard import (
    feature_threshold_expression,evaluate_expression,expression_names,
    expression_decision_report,expression_regression,feature_expression,
)

def test_threshold_decisions():
    expr=feature_threshold_expression(2,"a","b","c")
    assert evaluate_expression(expr,{"a":True,"b":False,"c":True})
    assert not evaluate_expression(expr,{"a":True,"b":False,"c":False})
    assert expression_names(expr,["a","b","c"])==("a","b","c")

def test_nested_threshold_and_negation():
    expr={"all":[{"at_least":{"count":2,"of":["a","b",{"not":"c"}]}},"d"]}
    assert evaluate_expression(expr,{"a":True,"b":False,"c":False,"d":True})
    assert not evaluate_expression(expr,{"a":True,"b":False,"c":True,"d":True})

@pytest.mark.parametrize("count",[0,True,3,-1,1.5])
def test_invalid_count(count):
    with pytest.raises(ValueError):
        feature_threshold_expression(count,"a","b")

def test_duplicate_and_unknown_branch():
    with pytest.raises(ValueError):
        feature_threshold_expression(2,"a","a")
    with pytest.raises(ValueError):
        evaluate_expression(feature_threshold_expression(1,"a","b"),{"a":True})

def test_node_budget():
    with pytest.raises(ValueError):
        feature_expression({"at_least":{"count":1,"of":["a","b"]}},["a","b"],max_nodes=2)

def test_reports_and_regression():
    expr=feature_threshold_expression(1,"a","b")
    before={"a":True,"b":False}
    after={"a":False,"b":False}
    assert expression_decision_report(expr,before)=={"allowed":True,"evaluated":before}
    assert expression_regression(expr,before,after)=={"before":True,"after":False,"regression":True}

def test_invalid_snapshot_value():
    with pytest.raises(ValueError):
        evaluate_expression(feature_threshold_expression(1,"a"),{"a":1})
