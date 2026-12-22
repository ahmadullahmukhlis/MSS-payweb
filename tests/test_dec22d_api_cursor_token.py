from pyweb.api_cursor_token import *

def test_feature_1():
    K=b'x'*32
    P=cursor_timed_contract(['id'],{'id':int})
    C=cursor_timed_codec(K,'items',{},P)
    T=cursor_timed_encode(C,{'id':1},P,100)
    assert P['ttl']==300

def test_feature_2():
    K=b'x'*32
    P=cursor_timed_contract(['id'],{'id':int})
    C=cursor_timed_codec(K,'items',{},P)
    T=cursor_timed_encode(C,{'id':1},P,100)
    assert cursor_timed_position({'id':1},P)==[1]

def test_feature_3():
    K=b'x'*32
    P=cursor_timed_contract(['id'],{'id':int})
    C=cursor_timed_codec(K,'items',{},P)
    T=cursor_timed_encode(C,{'id':1},P,100)
    assert len(cursor_query_digest({'x':1}))==64

def test_feature_4():
    K=b'x'*32
    P=cursor_timed_contract(['id'],{'id':int})
    C=cursor_timed_codec(K,'items',{},P)
    T=cursor_timed_encode(C,{'id':1},P,100)
    assert isinstance(cursor_timed_codec(K,'items',{},P),CursorCodec)

def test_feature_5():
    K=b'x'*32
    P=cursor_timed_contract(['id'],{'id':int})
    C=cursor_timed_codec(K,'items',{},P)
    T=cursor_timed_encode(C,{'id':1},P,100)
    assert isinstance(cursor_timed_encode(C,{'id':1},P,100),str)

def test_feature_6():
    K=b'x'*32
    P=cursor_timed_contract(['id'],{'id':int})
    C=cursor_timed_codec(K,'items',{},P)
    T=cursor_timed_encode(C,{'id':1},P,100)
    assert cursor_timed_decode(C,T,P,101)=={'id':1}

def test_feature_7():
    K=b'x'*32
    P=cursor_timed_contract(['id'],{'id':int})
    C=cursor_timed_codec(K,'items',{},P)
    T=cursor_timed_encode(C,{'id':1},P,100)
    assert cursor_timed_page(C,[{'id':1},{'id':2}],P,100,limit=1)['next_cursor'] is not None

def test_feature_8():
    K=b'x'*32
    P=cursor_timed_contract(['id'],{'id':int})
    C=cursor_timed_codec(K,'items',{},P)
    T=cursor_timed_encode(C,{'id':1},P,100)
    assert cursor_timed_resume(C,T,P,101,[{'id':1},{'id':2}])['data']==[{'id':2}]

def test_feature_9():
    K=b'x'*32
    P=cursor_timed_contract(['id'],{'id':int})
    C=cursor_timed_codec(K,'items',{},P)
    T=cursor_timed_encode(C,{'id':1},P,100)
    assert not cursor_timed_valid(C,T,P,400)

def test_feature_10():
    K=b'x'*32
    P=cursor_timed_contract(['id'],{'id':int})
    C=cursor_timed_codec(K,'items',{},P)
    T=cursor_timed_encode(C,{'id':1},P,100)
    assert callable(cursor_timed_dependency(K,'items',{},P,lambda:100))
