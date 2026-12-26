import pytest
from pyweb import horizon_history_retention as retention

def test_bounded_batches(monkeypatch):
    calls=[]
    def prune(db,actor,workers,authorize,**options):
        calls.append((workers,options["now"]))
        return {"removed":2,"more":len(calls)<3}
    monkeypatch.setattr(retention,"retention_authorized_prune",prune)
    result=retention.retention_authorized_batches(None,"owner",["a"*32],lambda *args:True,days=7,now=100,max_batches=2)
    assert result=={"removed":4,"more":True,"batches":2}
    assert calls==[(("a"*32,),100)]*2
    with pytest.raises(ValueError):
        retention.retention_authorized_batches(None,"owner",[],lambda *args:True,days=7,now=100)
