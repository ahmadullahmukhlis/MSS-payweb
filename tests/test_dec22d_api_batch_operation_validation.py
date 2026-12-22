from pyweb.api_batch_operation_validation import *

def test_feature_1():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    R=[{'id':'a','action':'add','data':{'x':1}},{'id':'b','action':'add','data':{'x':1}}]
    G={'a':[],'b':['a']}
    V={'add':lambda v:v}
    A={'add':lambda s,a,v,p:v['x']+sum(p.values())}
    D=N(transaction=lambda:nullcontext(None))
    assert operation_dependency_graph(R,A,G)=={'a':(),'b':('a',)}

def test_feature_2():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    R=[{'id':'a','action':'add','data':{'x':1}},{'id':'b','action':'add','data':{'x':1}}]
    G={'a':[],'b':['a']}
    V={'add':lambda v:v}
    A={'add':lambda s,a,v,p:v['x']+sum(p.values())}
    D=N(transaction=lambda:nullcontext(None))
    assert operation_dependency_order(R,A,G)==('a','b')

def test_feature_3():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    R=[{'id':'a','action':'add','data':{'x':1}},{'id':'b','action':'add','data':{'x':1}}]
    G={'a':[],'b':['a']}
    V={'add':lambda v:v}
    A={'add':lambda s,a,v,p:v['x']+sum(p.values())}
    D=N(transaction=lambda:nullcontext(None))
    assert operation_dependency_plan(R,A,G)['layers']==(('a',),('b',))

def test_feature_4():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    R=[{'id':'a','action':'add','data':{'x':1}},{'id':'b','action':'add','data':{'x':1}}]
    G={'a':[],'b':['a']}
    V={'add':lambda v:v}
    A={'add':lambda s,a,v,p:v['x']+sum(p.values())}
    D=N(transaction=lambda:nullcontext(None))
    assert operation_dependency_prepare(R,V,G)[1]['a'].data=={'x':1}

def test_feature_5():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    R=[{'id':'a','action':'add','data':{'x':1}},{'id':'b','action':'add','data':{'x':1}}]
    G={'a':[],'b':['a']}
    V={'add':lambda v:v}
    A={'add':lambda s,a,v,p:v['x']+sum(p.values())}
    D=N(transaction=lambda:nullcontext(None))
    assert operation_dependency_execute(D,R,V,A,G,actor=1,authorize=lambda *_:True)=={'a':1,'b':2}

def test_feature_6():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    R=[{'id':'a','action':'add','data':{'x':1}},{'id':'b','action':'add','data':{'x':1}}]
    G={'a':[],'b':['a']}
    V={'add':lambda v:v}
    A={'add':lambda s,a,v,p:v['x']+sum(p.values())}
    D=N(transaction=lambda:nullcontext(None))
    assert operation_dependency_targets(R,A,G,['b'])=={'a':(),'b':('a',)}

def test_feature_7():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    R=[{'id':'a','action':'add','data':{'x':1}},{'id':'b','action':'add','data':{'x':1}}]
    G={'a':[],'b':['a']}
    V={'add':lambda v:v}
    A={'add':lambda s,a,v,p:v['x']+sum(p.values())}
    D=N(transaction=lambda:nullcontext(None))
    assert operation_dependency_blocked(R,A,G,['a'])==('b',)

def test_feature_8():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    R=[{'id':'a','action':'add','data':{'x':1}},{'id':'b','action':'add','data':{'x':1}}]
    G={'a':[],'b':['a']}
    V={'add':lambda v:v}
    A={'add':lambda s,a,v,p:v['x']+sum(p.values())}
    D=N(transaction=lambda:nullcontext(None))
    assert operation_dependency_ready(R,A,G,['a'])==('b',)

def test_feature_9():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    R=[{'id':'a','action':'add','data':{'x':1}},{'id':'b','action':'add','data':{'x':1}}]
    G={'a':[],'b':['a']}
    V={'add':lambda v:v}
    A={'add':lambda s,a,v,p:v['x']+sum(p.values())}
    D=N(transaction=lambda:nullcontext(None))
    assert operation_dependency_response({'a':1},['a'])=={'results':[{'id':'a','result':1}]}

def test_feature_10():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    R=[{'id':'a','action':'add','data':{'x':1}},{'id':'b','action':'add','data':{'x':1}}]
    G={'a':[],'b':['a']}
    V={'add':lambda v:v}
    A={'add':lambda s,a,v,p:v['x']+sum(p.values())}
    D=N(transaction=lambda:nullcontext(None))
    assert operation_dependency_service(D,V,A,lambda *_:True)(R,G,1)=={'a':1,'b':2}
