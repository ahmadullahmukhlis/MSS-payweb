from pyweb.horizon_worker_history import history_fleet_readiness

def worker(key,done,failed,runtime):
    return {"worker":key*32,"minutes":60,"attempts":done+failed,"counts":{"done":done,"failed":failed,"retried":0},"average_runtime_ms":runtime}

def test_fleet_readiness():
    rows=[worker("a",10,0,10),worker("b",8,2,50),worker("c",0,0,None)]
    report=history_fleet_readiness(rows,minimum_rate=.9,minimum_attempts=5,maximum_ms=20)
    assert not report["ready"]
    assert report["failed"]=={"b"*32:("success_rate","runtime")}
    assert report["insufficient"]==("c"*32,)
    assert history_fleet_readiness(rows[:1])["ready"]
