from pyweb import cache_singleflight_loader as m
import asyncio
import pytest
async def load(): return 7
def run(fn): return asyncio.run(fn())

def test_singleflight_inventory():
    assert m.singleflight_inventory({'a':load})=={'a':load}

def test_singleflight_validate_report():
    assert m.singleflight_validate_report({'started':1,'joined':2,'failed':0,'pending':0})['joined']==2

def test_singleflight_stats_delta():
    assert m.singleflight_stats_delta({'started':0,'joined':0,'failed':0,'pending':0},{'started':1,'joined':0,'failed':0,'pending':0})['started']==1

def test_singleflight_report():
    assert m.singleflight_report({'started':1,'joined':1,'failed':0,'pending':0})['coalesced_ratio']==0.5

def test_singleflight_timeout_policy():
    assert m.singleflight_timeout_policy(1)==1

def test_singleflight_load_batch():
    assert run(_batch)=={'a':7}

def test_singleflight_load_outcomes():
    assert run(_outcomes)['a']=={'ok':True,'value':7}

def test_singleflight_require_idle():
    assert run(_idle)['pending']==0

def test_singleflight_wait_bounded():
    assert run(_wait)==()

def test_singleflight_run_observed():
    assert run(_observed)['delta']['started']==1

async def _batch(): return await m.singleflight_load_batch(m.AsyncSingleFlight(),{'a':load},timeout=1)
async def _outcomes(): return await m.singleflight_load_outcomes(m.AsyncSingleFlight(),{'a':load},timeout=1)
async def _idle(): return m.singleflight_require_idle(m.AsyncSingleFlight())
async def _wait(): return await m.singleflight_wait_bounded(m.AsyncSingleFlight(),1)
async def _observed(): return await m.singleflight_run_observed(m.AsyncSingleFlight(),{'a':load},timeout=1)
