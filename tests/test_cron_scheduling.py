from datetime import datetime,timezone
import pytest
from pyweb import Database
from pyweb.distributed import Lease
from pyweb.cron import Cron,CronScheduler
from pyweb.scaffold import new_project


def instant(year,month,day,hour,minute):
    return datetime(year,month,day,hour,minute,tzinfo=timezone.utc)


@pytest.fixture
def db(tmp_path):
    database=Database('sqlite:///'+str(tmp_path/'schedule.db'))
    Lease.__table__.create(database.engine)
    yield database
    database.engine.dispose()


def test_cron_fields_and_day_semantics():
    cron=Cron('*/15 9-10 * * 1-5')
    assert cron.matches(instant(2026,12,7,9,15))
    assert not cron.matches(instant(2026,12,7,9,16))
    assert not cron.matches(instant(2026,12,6,9,15))
    assert Cron('0 9 1 * 1').matches(instant(2026,12,7,9,0))
    assert Cron('0 9 1 * 1').matches(instant(2026,12,1,9,0))
    assert Cron('0 9 * * 7').matches(instant(2026,12,6,9,0))
    assert Cron('0,30 9 * 12 *').matches(instant(2026,12,7,9,30))


def test_invalid_expressions_and_naive_time():
    for expression in ('* * * *','60 * * * *','*/0 * * * *','0 25 * * *','* * * * 8','1-0 * * * *','@daily','0 0 * * MON'):
        with pytest.raises(ValueError):Cron(expression)
    with pytest.raises(ValueError):Cron('* * * * *').matches(datetime(2026,12,7))


def test_shared_slot_timezone_and_next_day(db):
    first=CronScheduler(db);second=CronScheduler(db)
    calls=[]
    for scheduler in (first,second):
        scheduler.daily_at('daily','09:00',lambda:calls.append('run'),timezone_name='Asia/Kabul')
    now=instant(2026,12,7,4,30)
    assert first.tick(now)==[{'name':'daily','status':'ran'}]
    assert second.tick(now)==[]
    assert first.tick(instant(2026,12,7,4,31))==[]
    assert second.tick(instant(2026,12,8,4,30))==[{'name':'daily','status':'ran'}]
    assert calls==['run','run']
    assert first.describe()[0]['timezone']=='Asia/Kabul'


def test_overlap_condition_failure_and_release(db):
    scheduler=CronScheduler(db)
    calls=[]
    def fail():raise RuntimeError('secret should not appear in output')
    scheduler.cron('busy','* * * * *',lambda:calls.append('busy'),without_overlapping=60)
    scheduler.cron('disabled','* * * * *',lambda:calls.append('disabled'),when=lambda:False)
    scheduler.cron('failure','* * * * *',fail,without_overlapping=60)
    scheduler.hourly('success',lambda:calls.append('success'))
    owner=scheduler.leases.acquire(scheduler._key('busy')+':overlap',60)
    assert owner
    result=scheduler.tick(instant(2026,12,7,9,0))
    assert [x['status'] for x in result]==['skipped_overlap','skipped_condition','failed','ran']
    assert calls==['success']
    assert scheduler.leases.acquire(scheduler._key('failure')+':overlap',60)
    assert scheduler.tick(instant(2026,12,7,9,0))==[]


def test_dst_repeated_hour_has_two_utc_slots(db):
    scheduler=CronScheduler(db)
    scheduler.daily_at('fall','01:30',lambda:None,timezone_name='America/New_York')
    assert scheduler.tick(instant(2026,11,1,5,30))[0]['status']=='ran'
    assert scheduler.tick(instant(2026,11,1,6,30))[0]['status']=='ran'


def test_generated_schedule_config(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    root=new_project('demo','api')
    assert 'cron_scheduler=CronScheduler' in (root/'app/schedule.py').read_text()
