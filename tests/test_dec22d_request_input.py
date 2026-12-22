from pyweb.request_input import *

def test_feature_1():
    schema={'name':{'type':str,'nullable':True},'age':{'type':int}}
    assert patch_field_policy({'name':{'type':str}})=={'name':(str,False,False)}

def test_feature_2():
    schema={'name':{'type':str,'nullable':True},'age':{'type':int}}
    assert patch_input_states({'name':None},schema)=={'name':'null','age':'missing'}

def test_feature_3():
    schema={'name':{'type':str,'nullable':True},'age':{'type':int}}
    assert patch_input_validate({'name':None},schema)=={'name':None}

def test_feature_4():
    schema={'name':{'type':str,'nullable':True},'age':{'type':int}}
    assert patch_input_apply({'name':'A','age':2},{'name':None},schema)=={'name':None,'age':2}

def test_feature_5():
    schema={'name':{'type':str,'nullable':True},'age':{'type':int}}
    assert patch_input_changed({'name':'A','age':2},{'age':2,'name':'B'},schema)=={'name':'B'}

def test_feature_6():
    schema={'name':{'type':str,'nullable':True},'age':{'type':int}}
    assert patch_input_nulls({'name':None},schema)==('name',)

def test_feature_7():
    schema={'name':{'type':str,'nullable':True},'age':{'type':int}}
    assert patch_input_restrict({'age':3},schema,('age',))=={'age':3}

def test_feature_8():
    schema={'name':{'type':str,'nullable':True},'age':{'type':int}}
    assert patch_input_merge({'age':1},{'age':2},schema)=={'age':2}

def test_feature_9():
    schema={'name':{'type':str,'nullable':True},'age':{'type':int}}
    assert patch_input_preview({'name':'A'},{'name':None},schema)=={'changed':('name',),'nulls':('name',),'count':1}

def test_feature_10():
    schema={'name':{'type':str,'nullable':True},'age':{'type':int}}
    assert patch_input_commit({'age':1},{'age':2},schema,lambda version,changes:version==1 and changes=={'age':2},expected_version=1)
