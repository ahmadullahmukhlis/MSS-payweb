from datetime import datetime,timedelta,timezone
from email.utils import format_datetime
from starlette.responses import Response

from pyweb.http_cache_age import freshness_deadline, age_header_value, age_response, age_from_response, freshness_state, cache_age_decision, cache_age_inventory, cache_age_expired, cache_age_report, cache_age_revalidate

def test_freshness_deadline():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1)
    assert freshness_deadline(a,60)==a+s


def test_age_header_value():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1)
    assert age_header_value(a,a+s)=='60'


def test_age_response():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1)
    assert age_response(Response(),a,a+s).headers['age']=='60'


def test_age_from_response():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1)
    assert age_from_response(Response(headers={'Date':format_datetime(a,usegmt=True)}),now=a+s)==60


def test_freshness_state():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1)
    assert freshness_state(60,61,stale_while_revalidate=10)=='stale'


def test_cache_age_decision():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1)
    assert cache_age_decision(60,65,stale_while_revalidate=10)['serve']


def test_cache_age_inventory():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1)
    assert cache_age_inventory({'a':{'date':a}},now=a+s)=={'a':60}


def test_cache_age_expired():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1)
    assert cache_age_expired({'a':{'date':a,'max_age':60}},now=a+s)==('a',)


def test_cache_age_report():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1)
    assert cache_age_report({'a':{'date':a,'max_age':60}},now=a)['a']['fresh']


def test_cache_age_revalidate():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1)
    assert cache_age_revalidate(Response(headers={'Date':format_datetime(a,usegmt=True)}),now=a+s,max_age=60)['revalidate']
