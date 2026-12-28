import pytest
from itertools import repeat
from pyweb import core_provider_dependency_order as m
class A:pass
class B:requires=(A,)
class C:requires=(A,)
class D:requires=(B,C)

def test_deep_graph_iterative():
    kinds=[type("P0",(),{})]
    for i in range(1,1200):kinds.append(type("P"+str(i),(),{"requires":(kinds[-1],)}))
    assert tuple(type(p) for p in m.ordered_providers(k() for k in reversed(kinds)))==tuple(kinds)

def test_dependency_inventory_validation():
    for requires in ("a",[[]],[A,A],repeat(A)):
        bad=type("Bad",(),{"requires":requires})
        with pytest.raises(ValueError):m.ordered_providers([A(),bad()])
    with pytest.raises(ValueError):m.ordered_providers(repeat(A()))

def test_layers_use_single_dependency_snapshot():
    b=type("Once",(),{"requires":iter([A])})
    assert tuple(tuple(type(p) for p in layer) for layer in m.provider_startup_layers([b(),A()]))==((A,),(b,))

def test_subset_handles_shared_dependencies():
    assert tuple(type(p) for p in m.provider_startup_subset([D(),C(),B(),A()],[D,B]))==(A,B,C,D)

def test_critical_path_costs():
    report=m.provider_startup_costs([D(),C(),B(),A()],{A:1,B:4,C:2,D:1})
    assert report["duration"]==6 and report["completion"][C]==3
    with pytest.raises(ValueError):m.provider_startup_costs([A()],{A:float("nan")})
