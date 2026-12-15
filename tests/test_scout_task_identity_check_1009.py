from unittest.mock import Mock
import pytest
from pyweb.scout import MeiliEngine

def test_task_identity_and_index_validation():
    engine=object.__new__(MeiliEngine);engine.index="items"
    engine._call=Mock(return_value={"uid":7,"indexUid":"items","status":"succeeded"})
    assert engine.task(7)=="succeeded"
    engine._call.return_value={"uid":8,"indexUid":"items","status":"succeeded"}
    with pytest.raises(ValueError):engine.task(7)
    engine._call.return_value={"uid":7,"indexUid":"other","status":"succeeded"}
    with pytest.raises(PermissionError):engine.task(7)
