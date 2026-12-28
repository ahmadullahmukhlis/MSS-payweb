from datetime import datetime,timedelta,timezone

from pyweb.scheduler_run_key import scheduled_run_key, run_identity, parse_run_identity, run_identity_json, run_identity_from_json, run_identity_batch, run_identity_index, run_identity_pending, run_identity_partition, run_identity_changes, run_identity_claim

def test_run_identity():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1)
    assert run_identity('x',a)['key']==scheduled_run_key('x',a)


def test_parse_run_identity():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1)
    assert parse_run_identity(run_identity('x',a))==run_identity('x',a)


def test_run_identity_json():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1)
    assert 'namespace' in run_identity_json('x',a)


def test_run_identity_from_json():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1)
    assert run_identity_from_json(run_identity_json('x',a))==run_identity('x',a)


def test_run_identity_batch():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1)
    assert len(run_identity_batch('x',[a,b]))==2


def test_run_identity_index():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1)
    assert len(run_identity_index(run_identity_batch('x',[a,b])))==2


def test_run_identity_pending():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1)
    assert run_identity_pending(run_identity_batch('x',[a,b]),[scheduled_run_key('x',a)])[0]['instant']==b.isoformat()


def test_run_identity_partition():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1)
    assert len(run_identity_partition(run_identity_batch('x',[a,b]))[('default','x')])==2


def test_run_identity_changes():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1)
    assert len(run_identity_changes([],run_identity_batch('x',[a]))['added'])==1


def test_run_identity_claim():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1)
    assert run_identity_claim(run_identity('x',a),lambda k:False,lambda v:1) is None


def test_run_identity_canonical_timezone_and_namespace():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    local=a.astimezone(timezone(timedelta(hours=4,minutes=30)))
    assert scheduled_run_key("x",a)==scheduled_run_key("x",local)
    assert run_identity("x",local)==run_identity("x",a)
    assert scheduled_run_key("x",a,namespace="other")!=scheduled_run_key("x",a)
