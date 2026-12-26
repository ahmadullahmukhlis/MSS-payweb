import pytest
from pyweb import telescope_request_detail as detail

def test_batch_preflight(monkeypatch):
    calls=[]
    def read(db,actor,correlation,authorize,**options):
        assert authorize(actor,correlation)
        calls.append(correlation)
        return {"request":None}
    monkeypatch.setattr(detail,"request_detail",read)
    rows=["a"*32,"b"*32]
    with pytest.raises(PermissionError):
        detail.request_detail_batch(None,"owner",rows,lambda a,c:c==rows[0])
    assert not calls
    assert len(detail.request_detail_batch(None,"owner",rows,lambda *args:True))==2
    assert calls==rows
