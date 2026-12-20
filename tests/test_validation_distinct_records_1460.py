import pytest
from pyweb.validation_distinct_records import duplicate_indices
def test_distinct():
    assert duplicate_indices([],"id")==()
    assert duplicate_indices([{"id":1},{"id":1}],"id")==(1,)
    assert duplicate_indices([{"id":1},{"id":True}],"id")==()
    assert duplicate_indices([{"id":"A"},{"id":"a"}],"id",casefold=True)==(1,)
    with pytest.raises(ValueError): duplicate_indices([{}],"id")
    with pytest.raises(ValueError): duplicate_indices([{"id":[]}],"id")
