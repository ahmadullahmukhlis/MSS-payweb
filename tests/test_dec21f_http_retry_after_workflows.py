from pyweb.http_retry_after import retry_deadline,retry_after_seconds,parse_retry_after,retry_delay,retry_after_with_backoff,retry_fits_budget,retry_after_response,retry_after_report,retry_after_remaining,retry_after_batch

def test_retry_deadline():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert retry_deadline('10',now=t)==t+timedelta(seconds=10)

def test_retry_after_seconds():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert retry_after_seconds(t+timedelta(seconds=5),now=t)==5

def test_parse_retry_after():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert parse_retry_after(['7'],now=t)==7

def test_retry_delay():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert retry_delay('bad',fallback=2,now=t)==2

def test_retry_after_with_backoff():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert retry_after_with_backoff('2',3,now=t)==4

def test_retry_fits_budget():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert not retry_fits_budget('5',4,now=t)

def test_retry_after_response():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert retry_after_response(__import__('starlette.responses',fromlist=['Response']).Response(),5).headers['retry-after']=='5'

def test_retry_after_report():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert retry_after_report('2',now=t)['seconds']==2

def test_retry_after_remaining():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert retry_after_remaining(t+timedelta(seconds=2),now=t)==2

def test_retry_after_batch():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert retry_after_batch(['1','2'],now=t)==(1,2)
