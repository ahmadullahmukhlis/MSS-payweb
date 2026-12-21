from pyweb.resources import Resource
from pydantic import BaseModel
import pytest
class S(BaseModel):
    id:int
    group:str
class R(Resource):
    schema=S
rows=[{'id':2,'group':'b','secret':1},{'id':1,'group':'a','secret':2},{'id':3,'group':'b','secret':3}]

def test_filter_collection():
    assert R.filter_collection(rows,lambda r:r['id']>1)['data']==[{'id':2,'group':'b'},{'id':3,'group':'b'}]

def test_sort_collection():
    assert [r['id'] for r in R.sort_collection(rows,'id')['data']]==[1,2,3]

def test_distinct_field_values():
    assert R.distinct_field_values(rows,'group')==['b','a']

def test_count_by_field():
    assert R.count_by_field(rows,'group')=={'a':1,'b':2}

def test_first_resource():
    assert R.first_resource(rows)=={'data':{'id':2,'group':'b'}}

def test_sole_resource():
    assert R.sole_resource(rows[:1])==R.one(rows[0])

def test_collection_without_fields():
    assert R.collection_without_fields(rows,['group'])['data']==[{'id':2},{'id':1},{'id':3}]

def test_collection_with_links():
    assert R.collection_with_links(rows,{'next':None})['links']=={'next':None}

def test_collection_json_bytes():
    assert b'secret' not in R.collection_json_bytes(rows)

def test_resource_field_exists():
    assert R.resource_field_exists(rows[0],'id') and not R.resource_field_exists(rows[0],'secret')

def test_private_field_rejected():
    with pytest.raises(KeyError): R.sort_collection(rows,'secret')
    with pytest.raises(ValueError): R.collection_json_bytes(rows,maximum_bytes=1)
