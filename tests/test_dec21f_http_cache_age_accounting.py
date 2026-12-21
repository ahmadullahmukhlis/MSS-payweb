from pyweb.http_cache_age import parse_age,age_header,parse_http_date,corrected_initial_age,current_age,freshness_remaining,is_fresh,staleness,age_from_headers,age_report

def test_parse_age():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert parse_age('30')==30

def test_age_header():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert age_header(3)=='3'

def test_parse_http_date():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert parse_http_date('Thu, 01 Jan 2026 00:00:00 GMT')==t

def test_corrected_initial_age():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert corrected_initial_age(t,t,t+timedelta(seconds=2),3)==5

def test_current_age():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert current_age(t,t,t,t+timedelta(seconds=5))==5

def test_freshness_remaining():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert freshness_remaining(10,7)==3

def test_is_fresh():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert not is_fresh(10,10)

def test_staleness():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert staleness(10,12)==2

def test_age_from_headers():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert age_from_headers('Thu, 01 Jan 2026 00:00:00 GMT','2',now=t)==2

def test_age_report():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert age_report(10,12)['staleness']==2
