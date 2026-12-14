import pytest
from pyweb.envoyer import Releases

def test_activate_rollback_and_failed_check(tmp_path):
    releases=tmp_path/"releases";releases.mkdir()
    for name in ("r1","r2"):(releases/name).mkdir()
    service=Releases(tmp_path)
    assert service.activate("r1",check=lambda p:p.is_dir()) is None
    assert service.active()=="r1"
    with pytest.raises(RuntimeError):service.activate("r2",check=lambda p:False)
    assert service.active()=="r1"
    assert service.activate("r2",check=lambda p:True)=="r1"
    assert service.rollback("r1",check=lambda p:True)=="r2"
    assert service.active()=="r1"
    with pytest.raises(ValueError):service.activate("../outside",check=lambda p:True)
