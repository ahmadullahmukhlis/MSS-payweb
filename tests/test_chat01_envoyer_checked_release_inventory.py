import pytest
from pyweb.envoyer import Releases

@pytest.fixture
def releases(tmp_path):
    (tmp_path/"releases").mkdir()
    return Releases(tmp_path)

def test_empty_callbacks(releases):
    with pytest.raises(TypeError):
        releases.check_inventory(None)
    with pytest.raises(TypeError):
        releases.rollback_candidates(None)

def test_inventory(releases):
    (releases.releases/"v2").mkdir()
    (releases.releases/"v1").mkdir()
    (releases.releases/"alias").symlink_to(releases.releases/"v1")
    assert releases.names()==("v1","v2")

def test_checks(releases):
    (releases.releases/"v1").mkdir()
    assert releases.check_release("v1",lambda path: True)
    assert not releases.check_release("v1",lambda path: 1)
    assert releases.activate("v1",check=lambda path: True) is None
    assert releases.activate_if_current("v1",expected="v1",check=lambda path: True)=="v1"
