from pyweb.maintenance import Maintenance

def test_effective_maintenance_predicate(tmp_path,monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.maintenance.time.time",lambda:clock[0])
    maintenance=Maintenance(tmp_path)
    assert not maintenance.is_down()
    maintenance.down(duration=5)
    assert maintenance.is_down()
    clock[0]=105
    assert not maintenance.is_down()
    maintenance.path.write_text("invalid")
    assert maintenance.is_down()
    maintenance.up()
    assert not maintenance.is_down()
