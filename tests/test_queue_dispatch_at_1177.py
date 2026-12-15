from datetime import datetime,timezone
from unittest.mock import Mock
import pytest
from pyweb.queue import Queue

def test_dispatch_at(monkeypatch):
    monkeypatch.setattr("pyweb.queue.time.time",lambda:1000.5)
    queue=Queue(None)
    queue.dispatch=Mock(return_value=7)
    when=datetime.fromtimestamp(1010.2,timezone.utc)
    assert queue.dispatch_at("job",when,{"id":1})==7
    queue.dispatch.assert_called_once_with("job",{"id":1},11,session=None)
    with pytest.raises(ValueError):queue.dispatch_at("job",datetime(2026,1,1))
