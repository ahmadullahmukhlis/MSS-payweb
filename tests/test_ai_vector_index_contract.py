import pytest
from pyweb.ai import VectorIndex
@pytest.mark.parametrize("dimensions",[True,0,1.5,65537])
def test_invalid_dimensions(dimensions):
    with pytest.raises(ValueError):VectorIndex(dimensions)
@pytest.mark.parametrize("vector",[[True,1],["1",2],[10**1000,1],[float("inf"),1],None])
def test_invalid_vectors(vector):
    with pytest.raises(ValueError):VectorIndex(2).normalize(vector)
def test_valid_vectors_and_limit():
    index=VectorIndex(2)
    index.put("one",[3,4],"text")
    assert index.search([3,4])[0]["score"]==pytest.approx(1)
    with pytest.raises(ValueError):index.search([3,4],True)
