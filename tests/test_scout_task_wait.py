from unittest.mock import Mock
import pytest
from pyweb.scout import MeiliEngine

def test_wait_task_returns_terminal_state(monkeypatch):
    engine=object.__new__(MeiliEngine)
    engine.task=Mock(side_effect=["enqueued","processing","succeeded"])
    monkeypatch.setattr("pyweb.scout.time.sleep",lambda _:None)
    assert engine.wait_task(7)=="succeeded"
    assert engine.task.call_count==3

def test_wait_task_expires(monkeypatch):
    engine=object.__new__(MeiliEngine);engine.task=Mock(return_value="processing")
    ticks=iter([0,2])
    monkeypatch.setattr("pyweb.scout.time.monotonic",lambda:next(ticks))
    with pytest.raises(TimeoutError):engine.wait_task(7,timeout=1)
