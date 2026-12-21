from pyweb.queue_pool import PoolConfig

def test_capacity():
    p=PoolConfig(minimum=1,maximum=4,jobs_per_worker=4)
    assert p.capacity(3)==12

def test_minimum_capacity():
    p=PoolConfig(minimum=1,maximum=4,jobs_per_worker=4)
    assert p.minimum_capacity()==4

def test_maximum_capacity():
    p=PoolConfig(minimum=1,maximum=4,jobs_per_worker=4)
    assert p.maximum_capacity()==16

def test_uncovered_demand():
    p=PoolConfig(minimum=1,maximum=4,jobs_per_worker=4)
    assert p.uncovered_demand(20)==4

def test_scale_delta():
    p=PoolConfig(minimum=1,maximum=4,jobs_per_worker=4)
    assert p.scale_delta(12,1)==2

def test_scale_action():
    p=PoolConfig(minimum=1,maximum=4,jobs_per_worker=4)
    assert p.scale_action(12,1)=='up'

def test_downscale_delay():
    p=PoolConfig(minimum=1,maximum=4,jobs_per_worker=4)
    assert p.downscale_delay()==15

def test_with_limits():
    p=PoolConfig(minimum=1,maximum=4,jobs_per_worker=4)
    assert p.with_limits(2,3).target(0)==2

def test_with_capacity():
    p=PoolConfig(minimum=1,maximum=4,jobs_per_worker=4)
    assert p.with_capacity(2).target(6)==3

def test_plan():
    p=PoolConfig(minimum=1,maximum=4,jobs_per_worker=4)
    assert p.plan(20,2)=={'target':4,'delta':2,'action':'up','capacity':16,'uncovered':4}
