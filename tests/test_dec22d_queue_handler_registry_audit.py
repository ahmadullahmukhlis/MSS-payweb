from pyweb.queue_handler_registry_audit import *

def test_feature_1():
    from types import SimpleNamespace
    queue=SimpleNamespace(handlers={'a':lambda:None,'b':lambda:None})
    deps={'a':['b'],'b':[]}
    assert handler_dependency_graph(queue,deps)=={'a':('b',),'b':()}

def test_feature_2():
    from types import SimpleNamespace
    queue=SimpleNamespace(handlers={'a':lambda:None,'b':lambda:None})
    deps={'a':['b'],'b':[]}
    assert handler_dependency_missing(queue,{'a':['c']})=={'a':('c',)}

def test_feature_3():
    from types import SimpleNamespace
    queue=SimpleNamespace(handlers={'a':lambda:None,'b':lambda:None})
    deps={'a':['b'],'b':[]}
    assert handler_dependency_order(queue,deps)==('b','a')

def test_feature_4():
    from types import SimpleNamespace
    queue=SimpleNamespace(handlers={'a':lambda:None,'b':lambda:None})
    deps={'a':['b'],'b':[]}
    assert handler_dependency_layers(queue,deps)==(('b',),('a',))

def test_feature_5():
    from types import SimpleNamespace
    queue=SimpleNamespace(handlers={'a':lambda:None,'b':lambda:None})
    deps={'a':['b'],'b':[]}
    assert not handler_dependency_ready(queue,{'a':['b'],'b':['a']})

def test_feature_6():
    from types import SimpleNamespace
    queue=SimpleNamespace(handlers={'a':lambda:None,'b':lambda:None})
    deps={'a':['b'],'b':[]}
    assert handler_dependency_direct(queue,deps,'a')==('b',)

def test_feature_7():
    from types import SimpleNamespace
    queue=SimpleNamespace(handlers={'a':lambda:None,'b':lambda:None})
    deps={'a':['b'],'b':[]}
    assert handler_dependency_dependents(queue,deps,'b')==('a',)

def test_feature_8():
    from types import SimpleNamespace
    queue=SimpleNamespace(handlers={'a':lambda:None,'b':lambda:None})
    deps={'a':['b'],'b':[]}
    assert handler_dependency_closure(queue,deps,'a')==('b',)

def test_feature_9():
    from types import SimpleNamespace
    queue=SimpleNamespace(handlers={'a':lambda:None,'b':lambda:None})
    deps={'a':['b'],'b':[]}
    assert handler_dependency_report(queue,deps)['edges']==1

def test_feature_10():
    from types import SimpleNamespace
    queue=SimpleNamespace(handlers={'a':lambda:None,'b':lambda:None})
    deps={'a':['b'],'b':[]}
    assert handler_dependency_require(queue,deps)==('b','a')
