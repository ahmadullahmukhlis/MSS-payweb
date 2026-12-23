import asyncio
import pytest
from pyweb.octane_tasks import *
async def value():return 1
async def bad():raise ValueError('failed')

def test_task_names():
    assert task_names({'a':value})==('a',)

def test_task_subset():
    assert task_subset({'a':value,'b':bad},['a'])=={'a':value}

def test_task_batches():
    assert task_batches({'a':value,'b':bad},size=1)==({'a':value},{'b':bad})

def test_concurrent_report():
    assert asyncio.run(concurrent_report({'a':value}))=={'results':{'a':1},'errors':{}}

def test_concurrent_batches():
    assert asyncio.run(concurrent_batches({'a':value,'b':value},size=1))=={'a':1,'b':1}

def test_concurrent_selected():
    assert asyncio.run(concurrent_selected({'a':value,'b':bad},['a']))=={'a':1}

def test_task_report_summary():
    assert task_report_summary({'results':{'a':1},'errors':{}})['successful']

def test_task_report_require():
    with pytest.raises(RuntimeError):task_report_require({'results':{},'errors':{'a':'ValueError'}})

def test_concurrent_values():
    assert asyncio.run(concurrent_values({'a':value,'b':value}))==(1,1)

def test_concurrent_map():
    async def double(n):return n*2
    assert asyncio.run(concurrent_map([1,2],double))==(2,4)
