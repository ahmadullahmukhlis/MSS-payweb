from datetime import datetime,timedelta,timezone
import pytest
from pyweb.queue_failure_envelope import FailureEnvelope,failure_cohort_compare

def test_cohort_compare():
    base=datetime(2026,1,1,tzinfo=timezone.utc)
    at=lambda n:base+timedelta(seconds=n)
    rows=[FailureEnvelope("a",1,"TimeoutError",at(1)),FailureEnvelope("a",2,"TimeoutError",at(2)),
          FailureEnvelope("b",1,"ValueError",at(10))]
    result=failure_cohort_compare(rows,at(0),at(10),at(10),at(20))
    assert result["before"]["jobs"]==1 and result["before"]["events"]==2
    assert result["event_delta"]==-1 and result["job_delta"]==0
    assert result["error_deltas"]=={"TimeoutError":-2,"ValueError":1}
    with pytest.raises(ValueError):failure_cohort_compare(rows,at(0),at(10),at(5),at(15))
