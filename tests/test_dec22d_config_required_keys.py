from pyweb.config_required_keys import *

def test_feature_1():
    assert config_rule_inventory({'a':bool})=={'a':bool}

def test_feature_2():
    assert config_rule_report({'a':1},{'positive':lambda v:v['a']>0})=={'positive':True}

def test_feature_3():
    assert config_rule_require({'a':1},{'ok':lambda v:True})=={'a':1}

def test_feature_4():
    assert config_conditional_required(lambda v:True,['a'])({'a':1})

def test_feature_5():
    assert not config_exclusive_rule(['a','b'])({'a':1,'b':2})

def test_feature_6():
    assert config_at_least_one_rule(['a','b'])({'b':2})

def test_feature_7():
    assert config_typed_rules({'a':'2'},{'a':int},{},{'positive':lambda v:v['a']>0})=={'a':2}

def test_feature_8():
    assert config_rule_failures({}, {'bad':lambda v:False})==('bad',)

def test_feature_9():
    assert config_rule_fleet({'a':{}},{'ok':lambda v:True})=={'a':()}

def test_feature_10():
    assert config_rule_gate(lambda:{},{'ok':lambda v:True})()
