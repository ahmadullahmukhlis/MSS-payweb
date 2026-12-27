import pytest
from pyweb.orm_query_sort_application import stable_sort_fields,sort_to_parameter
def test_composite_stable_sort():
    columns={"score":object(),"tenant":object(),"id":object()}
    fields=stable_sort_fields(columns,[("score",True),("tenant",True)],["tenant","id"])
    assert fields==(("score",True),("tenant",True),("id",False))
    assert sort_to_parameter(columns,fields)=="-score,-tenant,id"
    with pytest.raises(ValueError):stable_sort_fields(columns,[],["id","id"])
    with pytest.raises(ValueError):stable_sort_fields(columns,[],["unknown"])
