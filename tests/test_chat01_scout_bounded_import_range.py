import pytest
from pyweb.scout_import import ModelImport
def test_bounds():
    obj=object.__new__(ModelImport)
    with pytest.raises(ValueError):obj.batch(1,after=10,through=9)
    with pytest.raises(ValueError):obj.run(1,through=True)
def test_forward_boundary():
    obj=object.__new__(ModelImport)
    calls=[]
    def batch(principal,**options):
        calls.append(options)
        return {"count":0,"task":None,"next_after":None}
    obj.batch=batch
    assert obj.run(1,through=10)["complete"]
    assert calls[0]["through"]==10
