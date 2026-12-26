import pytest
from fractions import Fraction
from pyweb.collection_sparse_vector import SparseVector

def v(): return SparseVector(4,{1:2,3:-1})
def test_dimension(): assert v().dimension()==4
def test_entries(): assert v().entries()==((1,2),(3,-1))
def test_value():
    assert v().value(0)==0
    with pytest.raises(IndexError): v().value(4)
def test_nonzero(): assert v().nonzero()==2
def test_total(): assert v().total()==1
def test_density(): assert v().density()==Fraction(1,2)
def test_dot():
    assert v().dot(SparseVector(4,{1:3}))==6
    with pytest.raises(ValueError): v().dot(SparseVector(3))
def test_add(): assert v().add(SparseVector(4,{1:-2})).entries()==((3,-1),)
def test_scale(): assert v().scale(0).entries()==()
def test_dense():
    assert v().dense()==(0,2,0,-1)
    with pytest.raises(ValueError): v().dense(limit=3)
    with pytest.raises(ValueError): SparseVector(2,[(0,0),(0,1)])
