import pytest
from pyweb.envoyer import Releases
from pyweb.envoyer_health import deploy
def test_failed_health_restores_previous_release(tmp_path):
    for name in ("old","new"):(tmp_path/"releases"/name).mkdir(parents=True)
    releases=Releases(tmp_path);releases.activate("old",check=lambda p:True)
    calls=[]
    def restart(path):calls.append(path.name);return True
    with pytest.raises(RuntimeError,match="previous release restored"):
        deploy(releases,"new",prepare=lambda p:True,restart=restart,healthy=lambda p:p.name=="old")
    assert releases.active()=="old" and calls==["new","old"]
    assert deploy(releases,"new",prepare=lambda p:True,restart=restart,healthy=lambda p:True)=={"active":"new","previous":"old"}
