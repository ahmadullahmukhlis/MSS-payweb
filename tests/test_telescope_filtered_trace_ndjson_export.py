import json
import pytest
from pyweb import telescope_trace as trace

def test_filtered_export(monkeypatch):
    calls=[]
    def read(reader,principal,correlation,*,limit,after,**filters):
        calls.append((after,filters))
        return {"events":[{"id":after+1}],"next_after":1 if after==0 else None}
    monkeypatch.setattr(trace,"trace_query_page",read)
    rows=list(trace.trace_query_export(None,"owner","a"*32,size=1,outcome="error"))
    assert [json.loads(v)["id"] for v in rows]==[1,2]
    assert calls==[(0,{"outcome":"error"}),(1,{"outcome":"error"})]
    with pytest.raises(RuntimeError):
        list(trace.trace_query_export(None,"owner","a"*32,size=1,max_pages=1))
