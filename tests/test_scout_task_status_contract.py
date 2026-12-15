import pytest
from pyweb.scout import MeiliEngine

def test_unknown_provider_task_state():
    engine=object.__new__(MeiliEngine);engine.index="records"
    engine._call=lambda *args:{"indexUid":"records","status":"unknown"}
    with pytest.raises(ValueError,match="Invalid search task status"):
        engine.task(1)

def test_known_provider_task_state():
    engine=object.__new__(MeiliEngine);engine.index="records"
    engine._call=lambda *args:{"indexUid":"records","status":"succeeded"}
    assert engine.task(1)=="succeeded"
