import pytest
from pydantic import BaseModel
from pyweb.resources import Resource

class Schema(BaseModel):
    id:int
    label:str

class R(Resource):
    schema=Schema

ROWS=[{"id":1,"label":"a","secret":"x"},{"id":2,"label":"b"}]

def test_resource_contracts():
    assert R.require_fields(ROWS[0],["id"])=={"id":1}
    assert R.authorized_item(ROWS[0],lambda k,v:k=="label")=={"label":"a"}
    assert len(R.authorized_collection(ROWS,lambda r:r["id"]==1)["data"])==1
    assert R.collection_slice(ROWS,1,2)["data"][0]["id"]==2
    assert len(R.unique_collection(ROWS,"id")["data"])==2
    assert R.partition_collection(ROWS,lambda r:r["id"]==2)["accepted"][0]["id"]==2
    assert R.strict_page({"total":2,"page":1,"per_page":2,"last_page":1,"data":ROWS})["meta"]["total"]==2
    assert len(list(R.bounded_ndjson(ROWS)))==2
    assert R.collection_summary(ROWS,"label")["distinct"]==2
    assert R.index_selection(ROWS,[1,0])["data"][0]["id"]==2
    with pytest.raises(ValueError): R.require_fields(ROWS[0],["secret"])
    with pytest.raises(ValueError): R.unique_collection([ROWS[0]]*2,"id")
    with pytest.raises(ValueError): list(R.bounded_ndjson(ROWS,maximum_bytes=1))
