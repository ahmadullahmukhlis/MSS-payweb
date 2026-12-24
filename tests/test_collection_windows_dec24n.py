from itertools import count,repeat
import pytest
from pyweb.collection_windows import combinations_of,cartesian_rows,consecutive_groups

def test_combinations_cardinality_and_exact_bound():
    assert list(combinations_of(range(4),2,max_results=6))==[(0,1),(0,2),(0,3),(1,2),(1,3),(2,3)]
    with pytest.raises(ValueError,match="result"):combinations_of(range(4),2,max_results=5)
    assert list(combinations_of([1],2,max_results=0))==[]
    with pytest.raises(ValueError,match="input"):combinations_of(count(),2,max_inputs=5)

def test_cartesian_aggregate_input_and_result_budget():
    assert list(cartesian_rows([1,2],["a","b"],max_inputs=4,max_results=4))==[(1,"a"),(1,"b"),(2,"a"),(2,"b")]
    with pytest.raises(ValueError,match="input"):cartesian_rows([1,2],count(),max_inputs=4)
    with pytest.raises(ValueError,match="result"):cartesian_rows(range(10),range(10),max_results=99)
    assert list(cartesian_rows([],count()))==[]
    assert list(cartesian_rows())==[()]

def test_grouping_bounded_even_with_infinite_equal_keys():
    assert consecutive_groups("aab",str,max_items=3,max_groups=2)==[("a",["a","a"]),("b",["b"])]
    with pytest.raises(ValueError,match="item"):consecutive_groups(repeat("a"),str,max_items=3)
    with pytest.raises(ValueError,match="count"):consecutive_groups(count(),int,max_groups=2)
    async def key(x):return x
    with pytest.raises(TypeError):consecutive_groups([1],key)

@pytest.mark.parametrize("value",[True,-1,10000001])
def test_invalid_result_budget(value):
    with pytest.raises(ValueError):combinations_of([1],1,max_results=value)
