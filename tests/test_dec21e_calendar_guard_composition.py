from pyweb.scheduler_calendar_exclusions import CalendarGuard

def test_with_inclusions():
    from datetime import date,datetime,timezone
    c=CalendarGuard(lambda:1,weekdays=[0,1,2,3,4],excluded=[date(2026,1,1)])
    assert c.with_inclusions([date(2026,1,3)]).permits_date(date(2026,1,3))

def test_without_exclusions():
    from datetime import date,datetime,timezone
    c=CalendarGuard(lambda:1,weekdays=[0,1,2,3,4],excluded=[date(2026,1,1)])
    assert c.without_exclusions([date(2026,1,1)]).permits_date(date(2026,1,1))

def test_without_inclusions():
    from datetime import date,datetime,timezone
    c=CalendarGuard(lambda:1,weekdays=[0,1,2,3,4],excluded=[date(2026,1,1)])
    assert not c.with_inclusions([date(2026,1,3)]).without_inclusions([date(2026,1,3)]).permits_date(date(2026,1,3))

def test_with_zone():
    from datetime import date,datetime,timezone
    c=CalendarGuard(lambda:1,weekdays=[0,1,2,3,4],excluded=[date(2026,1,1)])
    assert c.with_zone('Asia/Kabul').zone.key=='Asia/Kabul'

def test_with_clock():
    from datetime import date,datetime,timezone
    c=CalendarGuard(lambda:1,weekdays=[0,1,2,3,4],excluded=[date(2026,1,1)])
    assert c.with_clock(lambda:datetime(2026,1,2,tzinfo=timezone.utc))()==1

def test_with_callback():
    from datetime import date,datetime,timezone
    c=CalendarGuard(lambda:1,weekdays=[0,1,2,3,4],excluded=[date(2026,1,1)])
    assert c.with_callback(lambda:2).with_clock(lambda:datetime(2026,1,2,tzinfo=timezone.utc))()==2

def test_denied_dates():
    from datetime import date,datetime,timezone
    c=CalendarGuard(lambda:1,weekdays=[0,1,2,3,4],excluded=[date(2026,1,1)])
    assert c.denied_dates(date(2026,1,1),date(2026,1,3))==(date(2026,1,1),date(2026,1,3))

def test_count_permitted():
    from datetime import date,datetime,timezone
    c=CalendarGuard(lambda:1,weekdays=[0,1,2,3,4],excluded=[date(2026,1,1)])
    assert c.count_permitted(date(2026,1,1),date(2026,1,3))==1

def test_decision():
    from datetime import date,datetime,timezone
    c=CalendarGuard(lambda:1,weekdays=[0,1,2,3,4],excluded=[date(2026,1,1)])
    assert c.decision(datetime(2026,1,1,tzinfo=timezone.utc))['allowed'] is False

def test_run_at():
    from datetime import date,datetime,timezone
    c=CalendarGuard(lambda:1,weekdays=[0,1,2,3,4],excluded=[date(2026,1,1)])
    assert c.run_at(datetime(2026,1,2,tzinfo=timezone.utc))==1
