from pyweb.pennant_multi_guard import *
import pytest
from types import SimpleNamespace
def decision_test():
    from pyweb.pennant_guard import FeatureContext
    # Use a real Features instance and a lightweight snapshot override.
    from pyweb.pennant import Feature
    f=Features(None,{"a":Feature()});f.snapshot=lambda *a,**k:{"a":True}
    try: context=FeatureContext(subject="u",principal={"id":1})
    except TypeError: return False
    return feature_expression_decision(f,"a",context)

def test_feature_expression():
    assert feature_expression({"all":["a",{"not":"b"}]},["a","b"])=={"all":("a",{"not":"b"})}

def test_expression_names():
    assert expression_names({"all":["a","a","b"]},["a","b"])==("a","b")

def test_evaluate_expression():
    assert evaluate_expression({"all":["a",{"not":"b"}]},{"a":True,"b":False})

def test_feature_expression_decision():
    assert decision_test()

def test_require_feature_expression():
    assert callable(require_feature_expression(Features(None,{"a":__import__("pyweb.pennant",fromlist=["Feature"]).Feature()}),"a",lambda:None))

def test_feature_all_expression():
    assert feature_all_expression("a","b")=={"all":("a","b")}

def test_feature_any_expression():
    assert feature_any_expression("a","b")=={"any":("a","b")}

def test_feature_exclusion_expression():
    assert evaluate_expression(feature_exclusion_expression(["a"],["b"]),{"a":True,"b":False})

def test_expression_decision_report():
    assert expression_decision_report("a",{"a":True,"b":False})=={"allowed":True,"evaluated":{"a":True}}

def test_expression_regression():
    assert expression_regression("a",{"a":True},{"a":False})["regression"]
