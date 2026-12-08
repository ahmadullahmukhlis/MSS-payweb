import pytest
from pyweb.services import Scheduler
from pyweb.scheduler_task_registration_contract import TaskRegistry
def test_registry():
    registry=TaskRegistry(Scheduler())
    registry.every("cleanup",60,lambda:None)
    assert registry.inventory()=={"cleanup":60}
    registry.require("cleanup")
    with pytest.raises(ValueError):registry.every("cleanup",30,lambda:None)
    with pytest.raises(RuntimeError):registry.require("missing")
