import pytest
from pyweb.horizon_worker_selection import selection_health,selection_validate
def test_health():
    report={"workers":[{"id":"a"*32,"state":"idle","pause_requested":False,"last_seen":90,"expires":120}],"missing":["b"*32]}
    assert selection_health(report,now=100)["future_heartbeats"]==()
    assert selection_health(report,now=100)["expiring"]==("a"*32,)
    report["workers"][0]["payload"]="private"
    with pytest.raises(ValueError):selection_validate(report)
