from types import SimpleNamespace
from pyweb import queue_handler_registry_audit as audit

def test_partial_report(monkeypatch):
    queue=SimpleNamespace(handlers={"known":object()})
    monkeypatch.setattr(audit,"audit_page",lambda queue,limit:{"items":{"missing":3},"next_cursor":"missing"})
    report=audit.orphan_registry_report(queue,limit=1)
    assert report["orphan_jobs"]==3 and report["complete"] is False
    assert report["next_cursor"]=="missing"
    monkeypatch.setattr(audit,"audit_page",lambda queue,limit:{"items":{},"next_cursor":None})
    assert audit.orphan_registry_report(queue)["complete"] is True
