from pyweb import telescope_trace_summary as traces

def test_rollup(monkeypatch):
    group={"kind":"query","outcome":"error","events":1,"total_duration_ms":5,"max_duration_ms":5}
    monkeypatch.setattr(traces,"trace_summaries",lambda *args,**kwargs:{
        "a":{"events":1,"errors":1,"groups":[group]},
        "b":{"events":2,"errors":2,"groups":[{**group,"events":2,"total_duration_ms":14,"max_duration_ms":9}]},
        "c":{"events":0,"errors":0,"groups":[]}})
    report=traces.trace_summary_rollup(None,"owner",[],lambda *args:True)
    assert report["correlations"]==3 and report["nonempty"]==2
    assert report["events"]==report["errors"]==3
    assert report["groups"]==[{**group,"events":3,"total_duration_ms":19,"max_duration_ms":9}]
    assert report["error_rate"]==1
