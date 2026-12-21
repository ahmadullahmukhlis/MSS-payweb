from datetime import datetime,timedelta,timezone
from pyweb.cache_negative_entry_policy import NegativeEntry
class Fake:
    def __init__(self): self.values={}
    def get(self,k,d): return self.values.get(k,d)
    def put(self,k,v,ttl): self.values[k]=v
def _lookup(fn,a,s):
    c=Fake();fn(c,'x',a,lambda:None,ttl=s)
    return fn(c,'x',a,lambda:1,ttl=s)

from pyweb.cache_negative_entry_policy import negative_entry_json, negative_entry_parse, negative_entry_seconds, negative_entry_renew, negative_entry_cap, negative_inventory, negative_active_keys, negative_expired_keys, negative_reason_report, negative_lookup

def test_negative_entry_json():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NegativeEntry.create('not_found',a,s)
    assert 'not_found' in negative_entry_json(e)


def test_negative_entry_parse():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NegativeEntry.create('not_found',a,s)
    assert negative_entry_parse(negative_entry_json(e))==e


def test_negative_entry_seconds():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NegativeEntry.create('not_found',a,s)
    assert negative_entry_seconds(e,a)==60


def test_negative_entry_renew():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NegativeEntry.create('not_found',a,s)
    assert negative_entry_renew(e,a,s).expires_at==a+s


def test_negative_entry_cap():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NegativeEntry.create('not_found',a,s)
    assert negative_entry_cap(e,a).expires_at==a


def test_negative_inventory():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NegativeEntry.create('not_found',a,s)
    assert negative_inventory({'x':e})=={'x':e}


def test_negative_active_keys():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NegativeEntry.create('not_found',a,s)
    assert negative_active_keys({'x':e},a)==('x',)


def test_negative_expired_keys():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NegativeEntry.create('not_found',a,s)
    assert negative_expired_keys({'x':e},a+s)==('x',)


def test_negative_reason_report():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NegativeEntry.create('not_found',a,s)
    assert negative_reason_report({'x':e},a)=={'not_found':1}


def test_negative_lookup():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);e=NegativeEntry.create('not_found',a,s)
    assert _lookup(negative_lookup,a,s) is None
