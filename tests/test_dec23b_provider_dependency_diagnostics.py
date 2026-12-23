from pyweb.core_provider_dependency_order import *
class A: pass
class B: requires=(A,)
class C: requires=(B,)

def test_provider_graph():
    assert provider_graph([A(),B()])=={A:(),B:(A,)}

def test_provider_missing_dependencies():
    assert provider_missing_dependencies([C()])=={C:(B,)}

def test_provider_startup_layers():
    assert tuple(tuple(type(p) for p in g) for g in provider_startup_layers([C(),A(),B()]))==((A,),(B,),(C,))

def test_provider_dependents():
    assert provider_dependents([A(),B(),C()],A)==(B,)

def test_provider_transitive_dependencies():
    assert provider_transitive_dependencies([A(),B(),C()],C)==(A,B)

def test_provider_impact():
    assert tuple(map(type,provider_impact([A(),B(),C()],[B])))==(B,C)

def test_provider_startup_subset():
    assert tuple(map(type,provider_startup_subset([A(),B(),C()],[B])))==(A,B)

def test_provider_shutdown_order():
    assert tuple(map(type,provider_shutdown_order([A(),C(),B()])))==(C,B,A)

def test_provider_ready():
    assert tuple(map(type,provider_ready([C(),A(),B()],[A])))==(B,)

def test_provider_graph_changes():
    assert provider_graph_changes([A()],[A(),B()])["added"]==(B,)
