import pytest
from pyweb.filesystem_retention_plan import *
T=datetime(2026,1,1,tzinfo=timezone.utc);P=RetentionPolicy(timedelta(days=1));R=[("a",T-timedelta(days=2),False)]
def allow(*_):return True
def preview():return retention_preview(P,R,T,actor=1,authorize=allow)
def test_manifest():assert retention_manifest(P,R,T)[0]["key"]=="a"
def test_digest():assert len(retention_manifest_digest([]))==64
def test_report():assert retention_manifest_report(retention_manifest(P,R,T))["count"]==1
def test_auth():
    with pytest.raises(PermissionError):retention_manifest_authorize([],actor=None,authorize=allow)
def test_preview():assert preview()["keys"]==("a",)
def test_confirm():
    with pytest.raises(ValueError):retention_confirm(P,[("a",R[0][1],True)],T,preview()["digest"],actor=1,authorize=allow)
def test_changes():assert retention_manifest_changes(preview()["manifest"],[])["removed"]==("a",)
def test_execute():assert retention_execute_confirmed(P,R,T,preview()["digest"],lambda *_:False,actor=1,authorize=allow)=={"a":False}
def test_results():assert retention_execution_report({"a":True})["deleted"]==("a",)
def test_complete():
    with pytest.raises(RuntimeError):retention_require_complete({"a":False})
