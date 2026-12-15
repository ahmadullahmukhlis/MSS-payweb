from pyweb.collections import LazyCollection

def test_lazy_scan_consumes_only_requested_items():
    seen=[]
    def source():
        for x in range(1,5):
            seen.append(x)
            yield x
    totals=LazyCollection(source()).scan(lambda total,x:total+x,0)
    assert seen==[]
    assert totals.take(2).all()==[1,3]
    assert seen==[1,2]
    assert totals.all()==[6,10]
