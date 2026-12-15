from datetime import datetime,timezone
from unittest.mock import Mock
import pytest
from pyweb.queue import Queue

def test_reschedule_at_delegates_to_pending_job_policy(monkeypatch):
    monkeypatch.setattr("pyweb.queue.time.time",lambda:1000.5)
    queue=Queue(None)
    queue.reschedule=Mock(return_value=True)
    assert queue.reschedule_at(1,datetime.fromtimestamp(1010.2,timezone.utc))
    queue.reschedule.assert_called_once_with(1,11)
    with pytest.raises(ValueError):queue.reschedule_at(1,datetime(2026,1,1))
