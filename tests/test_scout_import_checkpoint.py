import pytest
from pyweb.scout_import import ModelImport
from pyweb.scout_import_checkpoint import import_checkpoint

class Importer(ModelImport):
    def __init__(self):self.engine=object();self.calls=[]
    def batch(self,principal,*,after,limit):
        self.calls.append((principal,after,limit))
        return {"count":2,"task":7,"next_after":9}

def test_checkpoint_only_returned_after_success():
    importer=Importer()
    def failed(engine,task):raise TimeoutError("unknown")
    with pytest.raises(TimeoutError):import_checkpoint(importer,"operator",after=3,limit=2,wait=failed)
    calls=[]
    result=import_checkpoint(importer,"operator",after=3,limit=2,wait=lambda e,t:calls.append((e,t)))
    assert calls==[(importer.engine,7)]
    assert importer.calls==[("operator",3,2),("operator",3,2)]
    assert result=={"indexed":2,"next_after":9,"finished":False,"task":7}
