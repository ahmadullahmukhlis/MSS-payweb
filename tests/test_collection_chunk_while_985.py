from pyweb.collections import collect
import pytest

def test_chunk_while_and_balanced_split():
    c=collect([1,1,2,2,3,1])
    assert [x.all() for x in c.chunk_while(lambda item,chunk:item==chunk.last())]==[[1,1],[2,2],[3],[1]]
    assert [x.all() for x in collect(range(7)).split(3)]==[[0,1,2],[3,4],[5,6]]
    assert collect([]).split(3).all()==[]
    assert [x.all() for x in collect([1,2]).split(20)]==[[1],[2]]
    with pytest.raises(ValueError):c.split(0)
