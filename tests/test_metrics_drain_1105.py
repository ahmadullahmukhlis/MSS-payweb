from pyweb.advanced import Metrics

def test_drain_resets_only_current_interval():
    m=Metrics()
    m.record("/items","GET",200,.5)
    m.record("/items","GET",200,.25)
    assert m.drain()==[{"route":"/items","method":"GET","status":200,"count":2,"duration_seconds":.75}]
    assert m.snapshot()==[]
    m.record("/items","GET",200,1)
    assert m.snapshot()[0]["count"]==1
