from pyweb.maintenance import Maintenance

def test_retry_after_never_exceeds_remaining_window(tmp_path,monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.maintenance.time.time",lambda:clock[0])
    m=Maintenance(tmp_path)
    m.down(60,duration=120)
    assert m.status()=={"active":True,"retry_after":60}
    clock[0]=215.5
    assert m.status()=={"active":True,"retry_after":5}
    clock[0]=220
    assert m.status()=={"active":False}
