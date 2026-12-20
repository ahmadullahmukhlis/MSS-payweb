import pytest
from pyweb.batch_chunks import chunks
def test_chunks():
    assert list(chunks(range(5),2))==[(0,1),(2,3),(4,)]
    assert list(chunks([],2))==[]
    assert list(chunks(iter([1,2]),2,strict=True))==[(1,2)]
    with pytest.raises(ValueError): list(chunks([1],2,strict=True))
    with pytest.raises(ValueError): list(chunks([],0))
