import pytest
from pyweb.validation import Validator

@pytest.mark.parametrize("rule,valid,invalid",[
    ("nonnegative",[0,1,0.5],[-1,True,"1"]),
    ("positive",[1,0.5],[0,-1,float("inf")]),
    ("negative",[-1,-0.5],[0,1,False]),
    ("hexadecimal",["00af","ABC"],["","0xFF","zz"]),
    ("slug_ascii",["hello-world","a1"],["-a","a--b","A","a b"]),
])
def test_scalar_rule(rule,valid,invalid):
    validator=Validator({"value":rule})
    assert all(validator.passes({"value":v}) for v in valid)
    assert all(validator.fails({"value":v}) for v in invalid)
