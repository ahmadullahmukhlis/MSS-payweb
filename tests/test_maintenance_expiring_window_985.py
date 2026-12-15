import pytest
from pyweb.maintenance import Maintenance

def test_expiring_window(tmp_path,monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.maintenance.time.time",lambda:clock[0])
    m=Maintenance(tmp_path)
    m.down(30,duration=60)
    assert m.status()=={"active":True,"retry_after":30}
    clock[0]=160
    assert m.status()=={"active":False}
    m.down()
    assert m.status()=={"active":True,"retry_after":60}
    with pytest.raises(ValueError):m.down(duration=True)
    m.up()
    assert m.status()=={"active":False}
