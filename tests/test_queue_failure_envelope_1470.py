import pytest
from datetime import datetime,timezone
from pyweb.queue_failure_envelope import FailureEnvelope
def test_envelope():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    e=FailureEnvelope.capture("j1",2,ValueError("secret"),now=t)
    assert e.error_type=="ValueError"
    assert e.as_dict()["attempt"]==2
    assert "secret" not in str(e.as_dict())
    assert e.as_dict()["occurred_at"]==t.isoformat()
    with pytest.raises(ValueError): FailureEnvelope.capture("j1",0,ValueError(),now=t)
