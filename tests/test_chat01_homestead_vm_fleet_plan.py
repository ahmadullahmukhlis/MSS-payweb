from dataclasses import replace
import pytest
from pyweb.homestead import VM,vm_fleet_plan,vm_fleet_diff
def test_fleet():
    a=VM("trusted/box","1.0")
    b=replace(a,host_port=8001)
    plan=vm_fleet_plan({"b":b,"a":a},max_memory=8192,max_cpus=8)
    assert tuple(plan["machines"])==("a","b")
    assert plan["memory"]==4096
    assert plan["memory_remaining"]==4096
    assert plan["cpus_remaining"]==4
    assert len(plan["machines"]["a"]["sha256"])==64
    assert vm_fleet_diff({"a":a},{"a":replace(a,memory=4096),"b":b})["changed"]==("a",)
    assert vm_fleet_diff({"a":a},{"b":b})["removed"]==("a",)
    for machines,options in [({"a":a,"b":a},{}),({"../a":a},{}),({"a":a},{"max_memory":1024}),({"a":a},{"max_cpus":1})]:
        with pytest.raises(ValueError):vm_fleet_plan(machines,**options)
