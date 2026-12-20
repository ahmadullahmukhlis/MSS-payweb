import pytest
from pyweb import queue_handler_registry_audit as m
from types import SimpleNamespace
def queue():return SimpleNamespace(handlers={"mail":lambda x:x,"report":lambda x:x})

def test_registered_names():
    assert m.registered_names(queue())==("mail","report")

def test_has_handler():
    assert m.has_handler(queue(),"mail")

def test_missing_handlers():
    assert m.missing_handlers(queue(),["mail","other"])==("other",)

def test_require_handlers():
    with pytest.raises(ValueError):
        m.require_handlers(queue(),["other"])

def test_unused_handlers():
    assert m.unused_handlers(queue(),["mail"])==("report",)

def test_registry_coverage():
    assert m.registry_coverage(queue(),["mail","other"])=={"required":2,"registered":1,"missing":1,"extra":1}

def test_orphan_job_count():
    def fake(q,*,limit):return {"missing":2}
    from unittest.mock import patch
    with patch.object(m,"unregistered_jobs",fake):assert m.orphan_job_count(queue())==2

def test_orphan_handler_names():
    from unittest.mock import patch
    with patch.object(m,"unregistered_jobs",return_value={"z":1,"a":2}):assert m.orphan_handler_names(queue())==("a","z")

def test_orphan_registry_report():
    from unittest.mock import patch
    with patch.object(m,"unregistered_jobs",return_value={"x":2}):assert m.orphan_registry_report(queue())["orphan_jobs"]==2

def test_registry_ready():
    from unittest.mock import patch
    with patch.object(m,"unregistered_jobs",return_value={}):assert m.registry_ready(queue(),["mail"])
