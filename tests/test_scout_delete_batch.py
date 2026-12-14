import pytest
from pyweb.scout import MeiliEngine
from pyweb.scout_delete_batch import delete_documents

class Engine(MeiliEngine):
    def __init__(self):self.index="test";self.calls=[]
    def _call(self,*args,**kwargs):
        self.calls.append((args,kwargs));return {"taskUid":3}

def test_validate_and_authorize_all_before_provider():
    e=Engine()
    with pytest.raises(PermissionError):delete_documents(e,1,["a","b"],lambda p,i,k:k=="a")
    with pytest.raises(ValueError):delete_documents(e,1,["a","a"],lambda *a:True)
    with pytest.raises(ValueError):delete_documents(e,1,["../x"],lambda *a:True)
    assert not e.calls
    assert delete_documents(e,1,["a","b"],lambda *a:True)==3
    assert e.calls==[(("POST","/indexes/test/documents/delete-batch"),{"json":["a","b"]})]
