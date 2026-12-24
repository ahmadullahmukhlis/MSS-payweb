from email.message import EmailMessage
from email import policy
from concurrent.futures import ThreadPoolExecutor
import pytest
from pyweb.mail_memory_transport import MemoryTransport


def message(subject="test"):
    m=EmailMessage()
    m["Subject"]=subject
    m.set_content("hello")
    return m


def size(m):
    return len(m.as_bytes(policy=policy.SMTP))


def test_budget_validation():
    for invalid in (0,True,-1,2**40+1):
        with pytest.raises(ValueError):
            MemoryTransport(max_total_bytes=invalid)


def test_legacy_unlimited():
    t=MemoryTransport()
    t.send(message())
    assert t.capacity_report()["remaining_bytes"] is None


def test_exact_byte_limit():
    m=message()
    t=MemoryTransport(max_total_bytes=size(m))
    t.send(m)
    assert t.capacity_report()["remaining_bytes"]==0
    with pytest.raises(OverflowError):
        t.send(m)
    assert len(t)==1


def test_atomic_batch_budget():
    m=message()
    t=MemoryTransport(max_total_bytes=size(m))
    with pytest.raises(OverflowError):
        t.send_many([m,m])
    assert len(t)==0


def test_batch_existing_budget():
    m=message()
    t=MemoryTransport(max_total_bytes=size(m)*2)
    t.send(m)
    with pytest.raises(OverflowError):
        t.send_many([m,m])
    assert len(t)==1
    assert t.send_many([m])==1


def test_reclaim_after_pop_and_clear():
    m=message()
    t=MemoryTransport(max_total_bytes=size(m))
    t.send(m)
    t.pop_first()
    assert t.capacity_report()["remaining_bytes"]==size(m)
    t.send(m)
    t.clear()
    assert t.capacity_report()["bytes"]==0


def test_count_limit_independent():
    t=MemoryTransport(capacity=1,max_total_bytes=100000)
    t.send(message())
    with pytest.raises(OverflowError):
        t.send(message())


def test_bounded_fifo_drain():
    a,b=message("a"),message("b")
    t=MemoryTransport()
    t.send_many([a,b])
    assert [str(m["Subject"]) for m in t.drain_up_to(2,max_bytes=size(a))]==["a"]
    assert t.subjects()==("b",)


def test_drain_never_skips_large_head():
    a,b=message("long subject"),message("b")
    t=MemoryTransport()
    t.send_many([a,b])
    assert t.drain_up_to(2,max_bytes=size(b))==()
    assert len(t)==2


def test_concurrent_admission():
    m=message()
    t=MemoryTransport(max_total_bytes=size(m)*2)
    def send(_):
        try:
            t.send(message())
            return True
        except OverflowError:
            return False
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(pool.map(send,range(10)))==2
    assert t.capacity_report()["remaining_bytes"]==0
