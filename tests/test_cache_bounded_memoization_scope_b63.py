import pytest
from itertools import repeat
from pyweb.cache_bounded_memoization_scope import MemoScope

def test_contract_1():
    s=MemoScope();assert s.remember('x',lambda:None) is None and s.remember('x',lambda:1) is None

def test_contract_2():
    s=MemoScope()
    with pytest.raises(RuntimeError):s.remember('x',lambda:s.remember('x',lambda:1))
    assert s.remember('x',lambda:2)==2

def test_contract_3():
    s=MemoScope(limit=1)
    with pytest.raises(RuntimeError):s.remember('x',lambda:s.remember('y',lambda:1))
    assert s.values=={}

def test_contract_4():
    s=MemoScope();assert s.remember_many(['a','b'],str.upper)=={'a':'A','b':'B'}

def test_contract_5():
    s=MemoScope();seen=[];s.remember_many(['a','a'],seen.append);assert seen==['a']

def test_contract_6():
    s=MemoScope(limit=2);s.remember('a',lambda:1);assert s.remember_many(['a','b'],lambda _:2)=={'a':1,'b':2}

def test_contract_7():
    s=MemoScope(limit=2);s.remember('a',lambda:1);seen=[]
    with pytest.raises(RuntimeError):s.remember_many(['b','c'],seen.append)
    assert seen==[]

def test_contract_8():
    with pytest.raises(ValueError):MemoScope(limit=2).remember_many(repeat('a'),lambda _:1)

def test_contract_9():
    with pytest.raises(TypeError):MemoScope().remember('a',None)

def test_contract_10():
    s=MemoScope();s.remember('x',lambda:1);s.forget('x');assert s.remember('x',lambda:2)==2
