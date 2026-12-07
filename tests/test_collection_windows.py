import pytest
from pyweb.collection_windows import *

def test_batched():
    assert list(batched([1,2,3],2))==[(1,2),(3,)]

def test_take():
    assert take(range(10),2)==[0,1]

def test_drop():
    assert list(drop([1,2,3],2))==[3]

def test_interleave():
    assert list(interleave([1,2],[3]))==[1,3,2]

def test_flatten_once():
    assert list(flatten_once([[1],[2]]))==[1,2]

def test_scan():
    assert list(scan([1,2],lambda a,b:a+b,0))==[0,1,3]

def test_tail():
    assert tail(range(5),2)==[3,4]

def test_consecutive_groups():
    assert consecutive_groups('aab',str)==[('a',['a','a']),('b',['b'])]

def test_insert_between():
    assert list(insert_between([1,2],0))==[1,0,2]

def test_combinations_of():
    assert list(combinations_of([1,2,3],2))==[(1,2),(1,3),(2,3)]

def test_cartesian_rows():
    assert list(cartesian_rows([1,2],['a']))==[(1,'a'),(2,'a')]

def test_enumerate_from():
    assert list(enumerate_from(['a']))==[(1,'a')]
