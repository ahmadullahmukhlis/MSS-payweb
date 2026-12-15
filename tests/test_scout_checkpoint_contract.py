import pytest
from pyweb.scout_import import ModelImport
from pyweb.scout_import_checkpoint import import_checkpoint
class Fake(ModelImport):
    def __init__(self,result):self.result=result;self.engine=object()
    def batch(self,principal,*,after,limit):return self.result
@pytest.mark.parametrize("result",[{"count":1,"next_after":None,"task":None},{"count":0,"next_after":2,"task":None},{"count":2,"next_after":1,"task":1},{"count":3,"next_after":None,"task":1},{"count":True,"next_after":None,"task":1}])
def test_invalid_checkpoint_never_waits(result):
    with pytest.raises(ValueError):
        import_checkpoint(Fake(result),1,after=1,limit=2,wait=lambda *a:pytest.fail("Invalid task was awaited"))
def test_valid_checkpoint_waits_before_advancing():
    fake=Fake({"count":2,"next_after":3,"task":7});calls=[]
    result=import_checkpoint(fake,1,after=1,limit=2,wait=lambda *args:calls.append(args))
    assert calls==[(fake.engine,7)]
    assert result=={"indexed":2,"next_after":3,"finished":False,"task":7}
