from pyweb.concurrency import Concurrency
import asyncio

def test_settle():
    assert Concurrency.settle({'a':lambda:1})=={'results':{'a':1},'errors':{}}

def test_map():
    assert Concurrency.map([1,2],lambda v:v*2)==[2,4]

def test_filter():
    assert Concurrency.filter([1,2,3],lambda v:v>1)==[2,3]

def test_partition():
    assert Concurrency.partition([1,2],lambda v:v>1)==([2],[1])

def test_all():
    assert Concurrency.all({'a':lambda:True})

def test_any():
    assert Concurrency.any({'a':lambda:False,'b':lambda:True})

def test_settle_async():
    assert asyncio.run(Concurrency.settle_async({'a':lambda:asyncio.sleep(0,result=1)}))=={'results':{'a':1},'errors':{}}

def test_map_async():
    assert asyncio.run(Concurrency.map_async([1,2],lambda v:asyncio.sleep(0,result=v*2)))==[2,4]

def test_filter_async():
    assert asyncio.run(Concurrency.filter_async([1,2],lambda v:asyncio.sleep(0,result=v>1)))==[2]

def test_partition_async():
    assert asyncio.run(Concurrency.partition_async([1,2],lambda v:asyncio.sleep(0,result=v>1)))==([2],[1])
