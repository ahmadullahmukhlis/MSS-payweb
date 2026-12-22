from pyweb.form_request import *

def test_feature_1():
    F=FormRequest({'name':'required|string'},authorize=lambda *_:True)
    R={'create':F}
    assert form_operation_registry(R)==R

def test_feature_2():
    F=FormRequest({'name':'required|string'},authorize=lambda *_:True)
    R={'create':F}
    assert form_operation_select(R,'create') is F

def test_feature_3():
    F=FormRequest({'name':'required|string'},authorize=lambda *_:True)
    R={'create':F}
    assert form_operation_validate(R,'create',{'name':'a'})=={'name':'a'}

def test_feature_4():
    F=FormRequest({'name':'required|string'},authorize=lambda *_:True)
    R={'create':F}
    assert form_operation_authorized(R,'create',1,None,{'name':'a'})=={'name':'a'}

def test_feature_5():
    F=FormRequest({'name':'required|string'},authorize=lambda *_:True)
    R={'create':F}
    assert 'name' in form_operation_errors(R,'create',{})

def test_feature_6():
    F=FormRequest({'name':'required|string'},authorize=lambda *_:True)
    R={'create':F}
    assert callable(form_operation_resolve)

def test_feature_7():
    F=FormRequest({'name':'required|string'},authorize=lambda *_:True)
    R={'create':F}
    assert callable(form_operation_dependency(R,lambda r:'create',lambda:1))

def test_feature_8():
    F=FormRequest({'name':'required|string'},authorize=lambda *_:True)
    R={'create':F}
    assert form_operation_batch(R,[('create',{'name':'a'})],1,None)==({'name':'a'},)

def test_feature_9():
    F=FormRequest({'name':'required|string'},authorize=lambda *_:True)
    R={'create':F}
    assert form_operation_report(R)['create']['max_bytes']==65536

def test_feature_10():
    F=FormRequest({'name':'required|string'},authorize=lambda *_:True)
    R={'create':F}
    assert form_operation_require(R,['create'])==R
