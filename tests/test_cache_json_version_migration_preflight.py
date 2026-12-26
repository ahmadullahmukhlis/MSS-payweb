import pytest
from pyweb.cache_json_codec import encode_versioned_document,decode_versioned_document,cache_document_upgrade

def test_migration_preflight():
    calls=[]
    data=encode_versioned_document({},2**31-1)
    with pytest.raises(ValueError):cache_document_upgrade(data,2**31,{2**31-1:lambda v:calls.append(v)})
    assert not calls

def test_migration_inventory_is_frozen():
    migrations={}
    def first(value):
        migrations[2]=lambda value:99
        return value+1
    migrations.update({1:first,2:lambda value:value+1})
    result=cache_document_upgrade(encode_versioned_document(1,1),3,migrations)
    assert decode_versioned_document(result,3)==3
