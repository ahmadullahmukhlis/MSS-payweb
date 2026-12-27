import pytest
from pyweb.agents import PersistentVectorIndex

@pytest.mark.parametrize("collection,capacity", [(None,1),(" ",1),("x",True),("x",0),("x",1000001)])
def test_invalid_collection(collection,capacity):
    with pytest.raises(ValueError):
        PersistentVectorIndex(None,collection,2,capacity)

def test_invalid_records_before_database_access():
    index=PersistentVectorIndex(None,"docs",2)
    for key,text in [(None,"ok"),(" ","ok"),("k",None)]:
        with pytest.raises(ValueError): index.put(key,[1,0],text)
    with pytest.raises(ValueError): index.put_many([(" ",[1,0],"ok")])
    with pytest.raises(ValueError): index.remove(None)
