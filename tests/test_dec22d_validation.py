from pyweb.validation import *

def test_feature_1():
    V=Validator({'a':'required|integer','b':'required|integer'})
    P=cross_field_order('a','b')
    assert P['fields']==('a','b')

def test_feature_2():
    V=Validator({'a':'required|integer','b':'required|integer'})
    P=cross_field_order('a','b')
    assert cross_field_rules({'order':P})['order']==P

def test_feature_3():
    V=Validator({'a':'required|integer','b':'required|integer'})
    P=cross_field_order('a','b')
    assert cross_field_errors({'a':2,'b':1},{'order':P})=={'a':['Invalid order']}

def test_feature_4():
    V=Validator({'a':'required|integer','b':'required|integer'})
    P=cross_field_order('a','b')
    assert cross_field_validate(V,{'a':1,'b':2},{'order':P})=={'a':1,'b':2}

def test_feature_5():
    V=Validator({'a':'required|integer','b':'required|integer'})
    P=cross_field_order('a','b')
    assert cross_field_order('a','b')['check']({'a':1,'b':1})

def test_feature_6():
    V=Validator({'a':'required|integer','b':'required|integer'})
    P=cross_field_order('a','b')
    assert not cross_field_distinct(['a','b'])['check']({'a':1,'b':1})

def test_feature_7():
    V=Validator({'a':'required|integer','b':'required|integer'})
    P=cross_field_order('a','b')
    assert cross_field_sum_limit(['a','b'],3)['check']({'a':1,'b':2})

def test_feature_8():
    V=Validator({'a':'required|integer','b':'required|integer'})
    P=cross_field_order('a','b')
    assert not cross_field_report(V,{'a':2,'b':1},{'order':P})['valid']

def test_feature_9():
    V=Validator({'a':'required|integer','b':'required|integer'})
    P=cross_field_order('a','b')
    assert cross_field_callback(V,{'order':P})({'a':1,'b':2})['a']==1

def test_feature_10():
    V=Validator({'a':'required|integer','b':'required|integer'})
    P=cross_field_order('a','b')
    assert cross_field_batch(V,[{'a':1,'b':2}],{'order':P})==({'a':1,'b':2},)
