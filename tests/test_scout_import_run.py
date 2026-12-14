import pytest
from pyweb.scout_import import ModelImport
from pyweb.scout_import_run import run_import
class Importer(ModelImport):
    def __init__(self):self.engine=object();self.calls=[]
    def batch(self,principal,*,after,limit):
        self.calls.append(after)
        return {"count":1,"task":after+1,"next_after":after+1 if after<2 else None}
def test_bounded_confirmed_import_and_resume():
    importer=Importer();confirmed=[]
    wait=lambda engine,task:confirmed.append(task)
    first=run_import(importer,1,max_batches=2,wait=wait)
    assert first=={"indexed":2,"finished":False,"next_after":2,"tasks":[1,2]}
    assert run_import(importer,1,after=first["next_after"],wait=wait)=={"indexed":1,"finished":True,"next_after":None,"tasks":[3]}
    assert confirmed==[1,2,3]
    with pytest.raises(ValueError):run_import(importer,1,max_batches=0)
