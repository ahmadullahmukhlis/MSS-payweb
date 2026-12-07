import asyncio
import json
import logging
from threading import Barrier
import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from pyweb import Application
from pyweb.concurrency import Concurrency,TaskFailures
from pyweb.log_context import log_context,current_context,ContextFilter,JsonFormatter,RequestContextMiddleware


def test_parallel_named_results_and_isolation():
    barrier=Barrier(2,timeout=3)
    def work():
        barrier.wait()
        return current_context()
    with log_context(request_id='parent'):
        assert Concurrency.run({'a':work,'b':work},workers=2)=={'a':{},'b':{}}
        assert current_context()=={'request_id':'parent'}


def test_failures_preserve_other_results():
    def fail():raise ValueError('private error')
    with pytest.raises(TaskFailures) as exc:
        Concurrency.run({'bad':fail,'good':lambda:42})
    assert exc.value.results=={'good':42}
    assert isinstance(exc.value.errors['bad'],ValueError)
    assert 'private error' not in str(exc.value)


def test_async_bound_and_isolation():
    async def main():
        active=peak=0
        async def task():
            nonlocal active,peak
            active+=1;peak=max(peak,active)
            try:
                assert current_context()=={}
                await asyncio.sleep(.01)
                return 1
            finally:active-=1
        with log_context(request_id='parent'):
            result=await Concurrency.run_async({str(i):task for i in range(8)},workers=2)
        assert peak==2 and sum(result.values())==8
    asyncio.run(main())


def test_invalid_task_configuration():
    with pytest.raises(ValueError):Concurrency.run({'bad':1})
    with pytest.raises(ValueError):Concurrency.run({},workers=0)
    with pytest.raises(ValueError):Concurrency.run({str(i):lambda:None for i in range(129)})


def test_nested_context_and_json_formatter():
    record=logging.LogRecord('test',logging.INFO,'test',1,'hello %s',('world',),None)
    with log_context(request_id='a'):
        with log_context(operation='sync'):
            ContextFilter().filter(record)
            data=json.loads(JsonFormatter().format(record))
            assert data['context']=={'request_id':'a','operation':'sync'}
            assert data['message']=='hello world'
        assert current_context()=={'request_id':'a'}
    assert current_context()=={}
    with pytest.raises(ValueError):
        with log_context(password='bad'):pass


def test_request_correlation_and_no_leakage():
    app=Application()
    app.add_middleware(RequestContextMiddleware)
    @app.get('/context')
    def endpoint(request:Request):
        return {'id':request.state.request_id,'context':current_context()}
    with TestClient(app) as client:
        a=client.get('/context',headers={'X-Request-ID':'untrusted'})
        b=client.get('/context')
        assert a.json()['id']==a.headers['X-Request-ID']==a.json()['context']['request_id']
        assert a.json()['id']!='untrusted'
        assert a.headers['X-Request-ID']!=b.headers['X-Request-ID']
    assert current_context()=={}
