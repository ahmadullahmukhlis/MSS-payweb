from pyweb.cron import CronScheduler
from datetime import datetime,timezone

def test_every_minutes():
    scheduler=CronScheduler(None)
    callback=lambda: None
    scheduler.every_minutes('job', callback, interval=5)
    assert scheduler.tasks['job'].cron.expression=='*/5 * * * *'

def test_every_hours():
    scheduler=CronScheduler(None)
    callback=lambda: None
    scheduler.every_hours('job', callback, interval=2, minute=15)
    assert scheduler.tasks['job'].cron.expression=='15 */2 * * *'

def test_weekly_on():
    scheduler=CronScheduler(None)
    callback=lambda: None
    scheduler.weekly_on('job', 1, '09:30', callback)
    assert scheduler.tasks['job'].cron.expression=='30 9 * * 1'

def test_weekdays_at():
    scheduler=CronScheduler(None)
    callback=lambda: None
    scheduler.weekdays_at('job','08:00',callback)
    assert scheduler.tasks['job'].cron.expression=='0 8 * * 1-5'

def test_weekends_at():
    scheduler=CronScheduler(None)
    callback=lambda: None
    scheduler.weekends_at('job','08:00',callback)
    assert scheduler.tasks['job'].cron.expression=='0 8 * * 0,6'

def test_monthly_on():
    scheduler=CronScheduler(None)
    callback=lambda: None
    scheduler.monthly_on('job',15,'06:00',callback)
    assert scheduler.tasks['job'].cron.expression=='0 6 15 * *'

def test_yearly_on():
    scheduler=CronScheduler(None)
    callback=lambda: None
    scheduler.yearly_on('job',2,29,'00:00',callback)
    assert scheduler.tasks['job'].cron.expression=='0 0 29 2 *'

def test_twice_daily():
    scheduler=CronScheduler(None)
    callback=lambda: None
    scheduler.twice_daily('job',6,18,callback,minute=15)
    assert scheduler.tasks['job'].cron.expression=='15 6,18 * * *'

def test_quarterly_on():
    scheduler=CronScheduler(None)
    callback=lambda: None
    scheduler.quarterly_on('job',1,'00:30',callback)
    assert scheduler.tasks['job'].cron.expression=='30 0 1 1,4,7,10 *'

def test_due_tasks():
    scheduler=CronScheduler(None)
    callback=lambda: None
    scheduler.daily_at('job','08:00',callback)
    assert scheduler.due_tasks(datetime(2026,1,1,8,tzinfo=timezone.utc))==('job',)
    assert scheduler.due_tasks(datetime(2026,1,1,9,tzinfo=timezone.utc))==()
