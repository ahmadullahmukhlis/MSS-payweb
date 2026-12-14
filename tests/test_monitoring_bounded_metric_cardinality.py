from pyweb.monitoring_bounded_metric_cardinality import LabelCounter
def test_counter():
    c=LabelCounter(["GET"])
    c.increment("GET")
    for i in range(100):c.increment(str(i))
    assert c.snapshot()=={"GET":1,"__other__":100}
