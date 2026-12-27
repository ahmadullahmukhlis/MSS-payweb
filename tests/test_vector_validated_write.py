import pytest
from pyweb.ai import VectorIndex

@pytest.mark.parametrize("key,text", [(None,"ok"),("x"*181,"ok"),(" ","ok"),("k",None),("k","é"*32769)])
def test_invalid_write(key,text):
    index=VectorIndex(2)
    with pytest.raises(ValueError): index.put(key,[1,0],text)
    assert index.count()==0

def test_failed_replacement_preserves_record():
    index=VectorIndex(2)
    index.put("k",[1,0],"old")
    with pytest.raises(ValueError): index.put("k",[0,0],"new")
    assert index.local_record("k")["text"]=="old"
