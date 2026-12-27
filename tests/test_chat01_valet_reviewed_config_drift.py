import pytest
from pyweb.valet import Site,configuration_plan,configuration_diff,inspect_configuration,write_configuration

def test_plan_and_diff():
    a=Site("a.test",3000)
    b=Site("b.test",3001)
    c=Site("c.test",3002)
    d=Site("d.test",3003)
    plan=configuration_plan(iter([b,a]))
    assert plan==configuration_plan([a,b])
    assert len(plan["sha256"])==len(plan["hosts_sha256"])==64
    diff=configuration_diff([a,b,c],[Site("a.test",4000),b,d])
    assert diff==dict(added=("d.test",),removed=("c.test",),changed=("a.test",),unchanged=("b.test",),configuration_changed=True,hosts_changed=True)
    assert not configuration_diff([a],[Site("a.test",4000)])["hosts_changed"]

def test_inspection(tmp_path):
    sites=[Site("a.test",3000)]
    assert inspect_configuration(tmp_path,sites)["state"]=="missing"
    path=write_configuration(tmp_path,sites)
    assert inspect_configuration(tmp_path,sites)["state"]=="matching"
    path.write_text("changed")
    assert inspect_configuration(tmp_path,sites)["state"]=="changed"
    path.write_bytes(b"x"*1048577)
    with pytest.raises(ValueError):inspect_configuration(tmp_path,sites)
    path.unlink()
    path.symlink_to(tmp_path/"other")
    with pytest.raises(ValueError):inspect_configuration(tmp_path,sites)
