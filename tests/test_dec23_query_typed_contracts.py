from pyweb.url_components import *

def test_query_integer():
    assert query_integer("/?n=3","n",minimum=0)==3

def test_query_boolean():
    assert query_boolean("/?a=false","a") is False

def test_query_choice():
    assert query_choice("/?a=x","a",["x"])=="x"

def test_query_required_keys():
    assert query_required_keys("/?a=x&b=y",["b"])=={"b":"y"}

def test_query_allow_only():
    assert query_allow_only("/?a=x",["a"])==[("a","x")]

def test_query_without_duplicates():
    assert query_without_duplicates("/?a=x&a=x")=="/?a=x"

def test_query_mask():
    assert query_pairs(query_mask("/?a=x",["a"]))==[("a","[redacted]")]

def test_query_compare():
    assert query_compare("/?a=x","/?a=y")=={"added":(("a","y"),),"removed":(("a","x"),)}

def test_query_set_pairs():
    assert query_set_pairs("/?a=x",[("b","y")])=="/?b=y"

def test_query_decimal():
    assert str(query_decimal("/?a=1.25","a"))=="1.25"
