import asyncio
import pytest
from pyweb.optional_value import OptionalValue as O

def test_optional_composition():
    assert O(1).contains(1) and not O(1).contains(True)
    assert O(1).require_type(int)==1
    assert O().recover_empty(lambda:O(2))==O(2)
    assert O.from_predicate(3,lambda v:v>2)==O(3)
    assert O.from_predicate(1,lambda v:v>2)==O()
    assert O.zip_many([O(1),O(2)],lambda a,b:a+b)==O(3)
    assert O.zip_many([O(),O(2)],lambda a,b:a+b)==O()
    with pytest.raises(TypeError): O(1).require_type(bool)
    async def run():
        async def plus(v): return v+1
        assert await O(1).map_async(plus)==O(2)
        assert await O(1).flat_map_async(lambda v:O(v+2))==O(3)
        assert await O(1).filter_async(lambda v:False)==O()
        assert await O().or_compute_async(lambda:4)==O(4)
        assert await O.traverse_async([1,2],lambda v:O(v*2))==O((2,4))
        with pytest.raises(TypeError): await O(1).flat_map_async(plus)
    asyncio.run(run())
