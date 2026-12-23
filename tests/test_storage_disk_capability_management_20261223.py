
import pytest
from pyweb.disks import Disks

def test_disk_controls(tmp_path):
    d=Disks()
    d.local("local",tmp_path/"a")
    d.alias("other","local")
    assert d.unresolved_count()==2
    assert d.require_names(["local","other"])==("local","other")
    assert d.warm(["local"])=={"local":"Storage"}
    assert d.resolved_count()==1
    assert d.supports("local","put","get")
    assert d.capability_report("local",["put","nonexistent"])=={"put":True,"nonexistent":False}
    assert d.require_default() is d.disk("local")
    clone=d.clone()
    assert clone.resolved_count()==0
    assert clone.names()==d.names()
    previous=d.disk("local")
    d.replace_factory("local",lambda:clone.disk("local"))
    assert d.disk("local") is not previous
    with pytest.raises(KeyError):
        d.require_names(["missing"])
    with pytest.raises(ValueError):
        d.capability_report("local",["_private"])
