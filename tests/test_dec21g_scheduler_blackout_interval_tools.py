from datetime import datetime,timedelta,timezone

from pyweb.scheduler_blackout_policy import normalize_blackouts, blackout_at, blackout_duration, next_blackout, blackout_release, clip_blackouts, available_intervals, available_duration, blackout_report, filter_blackout_instants

def test_normalize_blackouts():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    b=a+timedelta(hours=1)
    c=b+timedelta(hours=1)
    assert normalize_blackouts([(a,b),(b,c)])==((a,c),)


def test_blackout_at():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    b=a+timedelta(hours=1)
    c=b+timedelta(hours=1)
    assert blackout_at(b,[(a,c)])==(a,c)


def test_blackout_duration():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    b=a+timedelta(hours=1)
    c=b+timedelta(hours=1)
    assert blackout_duration([(a,c)]).total_seconds()==7200


def test_next_blackout():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    b=a+timedelta(hours=1)
    c=b+timedelta(hours=1)
    assert next_blackout(a,[(b,c)])==(b,c)


def test_blackout_release():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    b=a+timedelta(hours=1)
    c=b+timedelta(hours=1)
    assert blackout_release(b,[(a,c)])==c


def test_clip_blackouts():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    b=a+timedelta(hours=1)
    c=b+timedelta(hours=1)
    assert clip_blackouts([(a,c)],b,c)==((b,c),)


def test_available_intervals():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    b=a+timedelta(hours=1)
    c=b+timedelta(hours=1)
    assert available_intervals(a,c,[(b,c)])==((a,b),)


def test_available_duration():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    b=a+timedelta(hours=1)
    c=b+timedelta(hours=1)
    assert available_duration(a,c,[(b,c)]).total_seconds()==3600


def test_blackout_report():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    b=a+timedelta(hours=1)
    c=b+timedelta(hours=1)
    assert blackout_report(a,c,[(b,c)])['blocked'].total_seconds()==3600


def test_filter_blackout_instants():
    a=datetime(2026,1,1,tzinfo=timezone.utc)
    b=a+timedelta(hours=1)
    c=b+timedelta(hours=1)
    assert filter_blackout_instants([a,b,c],[(a,c)])==(c,)
