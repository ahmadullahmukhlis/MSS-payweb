from datetime import datetime,timezone
import pytest
from pyweb.queue_failure_envelope import FailureEnvelope

def test_failure_roundtrip():
    value=FailureEnvelope.capture("job",1,ValueError(),now=datetime(2026,1,1,tzinfo=timezone.utc))
    assert FailureEnvelope.from_dict(value.as_dict())==value
    with pytest.raises(ValueError):FailureEnvelope.from_dict({**value.as_dict(),"occurred_at":"2026-01-01"})
