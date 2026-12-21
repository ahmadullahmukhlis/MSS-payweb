from pyweb.scheduler_interval_alignment import slot_index,slot_at,is_aligned,slots_between,slots_count,seconds_until_slot,elapsed_since_slot,nearest_slot,next_slots,alignment_report

def test_slot_index():
    from datetime import datetime,timedelta,timezone
    a=datetime(2026,1,1,tzinfo=timezone.utc);step=timedelta(seconds=10)
    assert slot_index(a,a+step,step)==1

def test_slot_at():
    from datetime import datetime,timedelta,timezone
    a=datetime(2026,1,1,tzinfo=timezone.utc);step=timedelta(seconds=10)
    assert slot_at(a,2,step)==a+2*step

def test_is_aligned():
    from datetime import datetime,timedelta,timezone
    a=datetime(2026,1,1,tzinfo=timezone.utc);step=timedelta(seconds=10)
    assert not is_aligned(a,a+timedelta(seconds=1),step)

def test_slots_between():
    from datetime import datetime,timedelta,timezone
    a=datetime(2026,1,1,tzinfo=timezone.utc);step=timedelta(seconds=10)
    assert slots_between(a,a,a+2*step,step)==(a,a+step,a+2*step)

def test_slots_count():
    from datetime import datetime,timedelta,timezone
    a=datetime(2026,1,1,tzinfo=timezone.utc);step=timedelta(seconds=10)
    assert slots_count(a,a,a+2*step,step)==3

def test_seconds_until_slot():
    from datetime import datetime,timedelta,timezone
    a=datetime(2026,1,1,tzinfo=timezone.utc);step=timedelta(seconds=10)
    assert seconds_until_slot(a,a,step)==10

def test_elapsed_since_slot():
    from datetime import datetime,timedelta,timezone
    a=datetime(2026,1,1,tzinfo=timezone.utc);step=timedelta(seconds=10)
    assert elapsed_since_slot(a,a+timedelta(seconds=3),step)==3

def test_nearest_slot():
    from datetime import datetime,timedelta,timezone
    a=datetime(2026,1,1,tzinfo=timezone.utc);step=timedelta(seconds=10)
    assert nearest_slot(a,a+timedelta(seconds=8),step)==a+step

def test_next_slots():
    from datetime import datetime,timedelta,timezone
    a=datetime(2026,1,1,tzinfo=timezone.utc);step=timedelta(seconds=10)
    assert next_slots(a,a,step,2)==(a+step,a+2*step)

def test_alignment_report():
    from datetime import datetime,timedelta,timezone
    a=datetime(2026,1,1,tzinfo=timezone.utc);step=timedelta(seconds=10)
    assert alignment_report(a,a,step)['seconds_until_next']==10
