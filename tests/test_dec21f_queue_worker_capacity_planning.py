from pyweb.queue_worker_capacity_policy import WorkerCapacity

def test_usable():
    w=WorkerCapacity(8,2)
    assert w.usable()==6

def test_overcommitted():
    w=WorkerCapacity(8,2)
    assert w.overcommitted(8)==2

def test_with_reserved():
    w=WorkerCapacity(8,2)
    assert w.with_reserved(3).usable()==5

def test_with_slots():
    w=WorkerCapacity(8,2)
    assert w.with_slots(10).usable()==8

def test_additional_slots():
    w=WorkerCapacity(8,2)
    assert w.additional_slots(5,3)==2

def test_unallocated():
    w=WorkerCapacity(8,2)
    assert w.unallocated(5,3)==2

def test_plan():
    w=WorkerCapacity(8,2)
    assert w.plan(5,3)=={'available':1,'allocated':1,'unallocated':2,'overcommitted':0}

def test_require_slots():
    w=WorkerCapacity(8,2)
    assert w.require_slots(5,1)==1

def test_as_dict():
    w=WorkerCapacity(8,2)
    assert w.as_dict()=={'slots':8,'reserved':2}

def test_from_dict():
    w=WorkerCapacity(8,2)
    assert WorkerCapacity.from_dict(w.as_dict())==w
