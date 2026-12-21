from pyweb.validation_date_interval import date_span,date_count,date_range,date_clamp,date_intersection,date_overlaps,date_shift,weekdays_in_range,date_range_report,require_date_interval

def test_date_span():
    from datetime import date,timedelta
    a=date(2026,1,1);b=date(2026,1,3)
    assert date_span(a,b)==2

def test_date_count():
    from datetime import date,timedelta
    a=date(2026,1,1);b=date(2026,1,3)
    assert date_count(a,b)==3

def test_date_range():
    from datetime import date,timedelta
    a=date(2026,1,1);b=date(2026,1,3)
    assert date_range(a,b)==(a,date(2026,1,2),b)

def test_date_clamp():
    from datetime import date,timedelta
    a=date(2026,1,1);b=date(2026,1,3)
    assert date_clamp('2026-01-04',a,b)==b

def test_date_intersection():
    from datetime import date,timedelta
    a=date(2026,1,1);b=date(2026,1,3)
    assert date_intersection((a,b),(b,b))==(b,b)

def test_date_overlaps():
    from datetime import date,timedelta
    a=date(2026,1,1);b=date(2026,1,3)
    assert date_overlaps((a,b),(b,b))

def test_date_shift():
    from datetime import date,timedelta
    a=date(2026,1,1);b=date(2026,1,3)
    assert date_shift(a,b,1)==(a+timedelta(days=1),b+timedelta(days=1))

def test_weekdays_in_range():
    from datetime import date,timedelta
    a=date(2026,1,1);b=date(2026,1,3)
    assert len(weekdays_in_range(a,b))==2

def test_date_range_report():
    from datetime import date,timedelta
    a=date(2026,1,1);b=date(2026,1,3)
    assert date_range_report(a,b)['days']==3

def test_require_date_interval():
    from datetime import date,timedelta
    a=date(2026,1,1);b=date(2026,1,3)
    assert require_date_interval(a,a,b)==a
