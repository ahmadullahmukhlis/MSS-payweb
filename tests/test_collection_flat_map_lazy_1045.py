from pyweb.collections import LazyCollection

def test_lazy_flat_map_and_pluck():
    seen=[]
    def rows():
        for i in range(100):
            seen.append(i)
            yield {"values":[i,i+1]}
    stream=LazyCollection(rows()).pluck("values").flat_map(iter).take(3)
    assert seen==[]
    assert stream.all()==[0,1,1]
    assert seen==[0,1]
