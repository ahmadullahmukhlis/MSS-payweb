from fastapi import FastAPI
from starlette.responses import Response
from pyweb.http_response_timing import ResponseTimingMiddleware

def _measure(scope):
    rows=[]
    with scope('db',lambda *v:rows.append(v),clock=lambda:1): pass
    return rows
from pyweb.http_response_timing import timing_metric, timing_header, append_timing, elapsed_ms, timed_call, timing_summary, timing_budget, timing_context, install_response_timing, timed_response

def test_timing_metric():
    assert timing_metric('db',1.25)=='db;dur=1.250'


def test_timing_header():
    assert timing_header([('db',1),('app',2)])=='db;dur=1.000, app;dur=2.000'


def test_append_timing():
    assert append_timing(Response(),'db',1).headers['server-timing']=='db;dur=1.000'


def test_elapsed_ms():
    assert elapsed_ms(1,2)==1000


def test_timed_call():
    assert timed_call(lambda:2,clock=lambda:1)==(2,0)


def test_timing_summary():
    assert timing_summary([('db',2)])['total_ms']==2


def test_timing_budget():
    assert timing_budget([('db',2)],maximum_ms=1)['within_budget'] is False


def test_timing_context():
    assert _measure(timing_context)==[('db',0)]


def test_install_response_timing():
    assert install_response_timing(FastAPI()).user_middleware[0].cls is ResponseTimingMiddleware


def test_timed_response():
    assert timed_response(Response(),[('db',1)]).headers['server-timing']=='db;dur=1.000'
