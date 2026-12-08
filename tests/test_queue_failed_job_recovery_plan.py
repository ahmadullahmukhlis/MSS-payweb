import pytest
from pyweb.queue_failed_job_recovery_plan import Recovery

def test_guard():
    recovery=Recovery(None)
    with pytest.raises(PermissionError):recovery.apply("mail",[1])
    with pytest.raises(ValueError):recovery.apply("mail",[],confirmed=True)
    with pytest.raises(ValueError):recovery.plan("mail",limit=101)
