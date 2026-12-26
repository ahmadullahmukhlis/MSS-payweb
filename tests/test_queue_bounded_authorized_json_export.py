import json
import pytest
from pyweb import queue_authorized_payload_projection as projection

def test_export(monkeypatch):
    def projected(queue,identity,**policy):
        if identity==3:raise LookupError("Job unavailable")
        return {"id":identity,"payload":{"name":"سلام"}}
    monkeypatch.setattr(projection,"require_projected_job",projected)
    result=projection.projected_jobs_json(None,[1,2])
    assert [r["id"] for r in json.loads(result)]==[1,2]
    with pytest.raises(ValueError):projection.projected_jobs_json(None,[1,2],maximum_bytes=len(result.encode("utf-8"))-1)
    with pytest.raises(ValueError):projection.projected_jobs_json(None,[1,1])
    with pytest.raises(LookupError):projection.projected_jobs_json(None,[1,3])
