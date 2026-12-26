import pytest
from pyweb.queue_test_dispatch_recorder import RecordingQueue,fake_queue_select,fake_queue_assert_count,fake_queue_assert_any,fake_queue_assert_none

def test_fake_selection():
    queue=RecordingQueue()
    for name in ("a","b"):queue.register(name,lambda p:None)
    queue.dispatch("a",{"id":1})
    queue.dispatch("b",{"id":2},delay=3)
    assert fake_queue_assert_count(queue,lambda n,p,d:d>0,1)==(("b",{"id":2},3),)
    assert fake_queue_assert_any(queue,lambda n,p,d:p["id"]==1)[0][0]=="a"
    assert fake_queue_assert_none(queue,lambda n,p,d:n=="c")==()
    def mutate(n,p,d):
        p["id"]=99
        return True
    assert fake_queue_select(queue,mutate)[0][1]=={"id":1}
    with pytest.raises(TypeError):fake_queue_select(queue,lambda *args:1)
