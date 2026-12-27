import pytest
from unittest.mock import Mock
from pyweb.scout_import import ModelImport

def importer():
    service=object.__new__(ModelImport)
    service.batch=Mock(side_effect=[{"count":2,"task":1,"next_after":2},{"count":1,"task":2,"next_after":None}])
    service.engine=Mock()
    service.engine.task.return_value="succeeded"
    return service

def test_run():
    service=importer()
    assert service.run("actor",limit=2,wait=True)=={"count":3,"tasks":(1,2),"batches":2,"complete":True,"next_after":None}
    assert service.engine.task.call_count==2

def test_resume():
    assert importer().run("actor",max_batches=1)["next_after"]==2

def test_anonymous():
    service=importer()
    with pytest.raises(PermissionError):service.run(None)
    service.batch.assert_not_called()

@pytest.mark.parametrize("options",[{"max_batches":0},{"wait":1},{"after":-1}])
def test_budget(options):
    with pytest.raises(ValueError):importer().run("actor",**options)
