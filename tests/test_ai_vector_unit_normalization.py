import pytest
from pyweb.ai_vector_unit_normalization import unit_vector,unit_cosine

def test_unit_norm():
    assert unit_vector([3,4],dimension=2)==pytest.approx([.6,.8])

def test_large_magnitudes():
    assert unit_vector([1e308,1e308],dimension=2)==pytest.approx([2**-.5]*2)

def test_tiny_magnitudes():
    assert unit_vector([1e-300,0],dimension=2)==[1,0]

def test_zero_rejected():
    with pytest.raises(ValueError): unit_vector([0,0],dimension=2)

def test_dimension():
    with pytest.raises(ValueError): unit_vector([1],dimension=2)

def test_nonfinite():
    with pytest.raises(ValueError): unit_vector([float('inf')],dimension=1)

def test_boolean():
    with pytest.raises(ValueError): unit_vector([True],dimension=1)

def test_minimum_norm():
    with pytest.raises(ValueError): unit_vector([.1],dimension=1,minimum_norm=.2)

def test_orthogonal():
    assert unit_cosine([1,0],[0,1],dimension=2)==0

def test_opposite():
    assert unit_cosine([1,0],[-1,0],dimension=2)==-1
