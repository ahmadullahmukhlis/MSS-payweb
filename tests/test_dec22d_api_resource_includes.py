from pyweb.api_resource_includes import *

def test_feature_1():
    L={'items':lambda r:[{'id':r,'secret':'x'}]}
    F={'items':['id']}
    assert include_loader_contract(L)==L

def test_feature_2():
    L={'items':lambda r:[{'id':r,'secret':'x'}]}
    F={'items':['id']}
    assert include_loader_paths('items',L)==('items',)

def test_feature_3():
    L={'items':lambda r:[{'id':r,'secret':'x'}]}
    F={'items':['id']}
    assert include_loader_authorize('items',L,actor=1,authorize=lambda *_:True)==('items',)

def test_feature_4():
    L={'items':lambda r:[{'id':r,'secret':'x'}]}
    F={'items':['id']}
    assert include_loader_fields(F,['items'])['items']['fields']==('id',)

def test_feature_5():
    L={'items':lambda r:[{'id':r,'secret':'x'}]}
    F={'items':['id']}
    assert include_loader_project([{'id':1,'secret':2}],{'fields':['id'],'required':[]})==[{'id':1}]

def test_feature_6():
    L={'items':lambda r:[{'id':r,'secret':'x'}]}
    F={'items':['id']}
    assert include_loader_execute(1,'items',L,F,actor=1,authorize=lambda *_:True)=={'items':[{'id':1}]}

def test_feature_7():
    L={'items':lambda r:[{'id':r,'secret':'x'}]}
    F={'items':['id']}
    assert include_loader_response(1,'items',L,F,actor=1,authorize=lambda *_:True)['includes']['items']==[{'id':1}]

def test_feature_8():
    L={'items':lambda r:[{'id':r,'secret':'x'}]}
    F={'items':['id']}
    assert include_loader_report('items',L,F)['paths']==('items',)

def test_feature_9():
    L={'items':lambda r:[{'id':r,'secret':'x'}]}
    F={'items':['id']}
    assert include_loader_service(L,F,lambda *_:True)(1,'items',1)=={'items':[{'id':1}]}

def test_feature_10():
    L={'items':lambda r:[{'id':r,'secret':'x'}]}
    F={'items':['id']}
    assert include_loader_cost('items',L,{'items':2},maximum=2)==2
