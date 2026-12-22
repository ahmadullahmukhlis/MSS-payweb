from pyweb.queue_worker_capacity_policy import *

def test_feature_1():
    state=owner_capacity_pool(WorkerCapacity(3))
    token=owner_capacity_acquire(state,'a')
    assert owner_capacity_pool(WorkerCapacity(2))['owners']=={}

def test_feature_2():
    state=owner_capacity_pool(WorkerCapacity(3))
    token=owner_capacity_acquire(state,'a')
    assert owner_capacity_validate('worker')=='worker'

def test_feature_3():
    state=owner_capacity_pool(WorkerCapacity(3))
    token=owner_capacity_acquire(state,'a')
    assert owner_capacity_acquire(state,'worker') is not None

def test_feature_4():
    state=owner_capacity_pool(WorkerCapacity(3))
    token=owner_capacity_acquire(state,'a')
    assert len(owner_capacity_tokens(state,'a'))==1

def test_feature_5():
    state=owner_capacity_pool(WorkerCapacity(3))
    token=owner_capacity_acquire(state,'a')
    assert owner_capacity_release(state,'b',token) is False

def test_feature_6():
    state=owner_capacity_pool(WorkerCapacity(3))
    token=owner_capacity_acquire(state,'a')
    assert owner_capacity_release_all(state,'a')==1

def test_feature_7():
    state=owner_capacity_pool(WorkerCapacity(3))
    token=owner_capacity_acquire(state,'a')
    assert owner_capacity_usage(state,'a')==1

def test_feature_8():
    state=owner_capacity_pool(WorkerCapacity(3))
    token=owner_capacity_acquire(state,'a')
    assert owner_capacity_transfer(state,'a',token,'b')==token and owner_capacity_usage(state,'b')==1

def test_feature_9():
    state=owner_capacity_pool(WorkerCapacity(3))
    token=owner_capacity_acquire(state,'a')
    assert owner_capacity_report(state)['owners']=={'a':1}

def test_feature_10():
    state=owner_capacity_pool(WorkerCapacity(3))
    token=owner_capacity_acquire(state,'a')
    assert isinstance(owner_capacity_scope(state,'b'),__import__('contextlib').AbstractContextManager)
