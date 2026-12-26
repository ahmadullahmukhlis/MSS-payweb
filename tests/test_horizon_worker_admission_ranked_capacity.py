from pyweb.horizon_worker_selection import selection_ranked_admission

def test_rank():
    def worker(key,seen,expires):
        return {"id":key*32,"state":"idle","pause_requested":False,"last_seen":seen,"expires":expires}
    report={"workers":[worker("a",90,120),worker("b",99,120),worker("c",99,140)],"missing":[]}
    result=selection_ranked_admission(report,now=100,limit=2,minimum=3)
    assert result["selected"]==("c"*32,"b"*32)
    assert result["deferred"]==("a"*32,)
    assert not result["ready"] and result["shortfall"]==1
