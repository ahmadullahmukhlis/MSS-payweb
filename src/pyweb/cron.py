"""Five-field cron scheduling, IANA time zones and shared SQL leases."""
from dataclasses import dataclass
from datetime import datetime,timezone
import hashlib
import json
import re
import time
from zoneinfo import ZoneInfo
from .distributed import Leases
from .watcher_hooks import run_scheduled


def _field(value,low,high):
    if len(value)>128:raise ValueError('Cron field too long')
    result=set()
    for part in value.split(','):
        raw,sep,step=part.partition('/')
        if sep and (not re.fullmatch(r'[0-9]{1,3}',step) or not 1<=int(step)<=high-low+1):
            raise ValueError('Invalid cron step')
        stride=int(step) if sep else 1
        if raw=='*':
            start,end=low,high
        elif re.fullmatch(r'[0-9]{1,2}-[0-9]{1,2}',raw):
            start,end=map(int,raw.split('-'))
        elif not sep and re.fullmatch(r'[0-9]{1,2}',raw):
            start=end=int(raw)
        else:raise ValueError('Invalid cron field')
        if not low<=start<=end<=high:raise ValueError('Cron value out of range')
        result.update(range(start,end+1,stride))
    return frozenset(result)


class Cron:
    def __init__(self,expression):
        if not isinstance(expression,str) or len(expression)>512:
            raise ValueError('Invalid cron expression')
        fields=expression.split()
        if len(fields)!=5:raise ValueError('Expected five cron fields')
        self.expression=' '.join(fields)
        self.minute,self.hour,self.day,self.month,dow=(
            _field(value,*bounds) for value,bounds in zip(fields,((0,59),(0,23),(1,31),(1,12),(0,7))))
        self.weekday=frozenset(0 if day==7 else day for day in dow)
        self.any_day=fields[2]=='*'
        self.any_weekday=fields[4]=='*'

    def matches(self,instant):
        if not isinstance(instant,datetime) or instant.utcoffset() is None:
            raise ValueError('Expected timezone-aware datetime')
        if instant.minute not in self.minute or instant.hour not in self.hour or instant.month not in self.month:
            return False
        dom=instant.day in self.day
        dow=(instant.weekday()+1)%7 in self.weekday
        if self.any_day:return dow
        if self.any_weekday:return dom
        return dom or dow


@dataclass(frozen=True)
class Task:
    name:str
    cron:Cron
    zone:ZoneInfo
    callback:object
    overlap_seconds:int|None
    condition:object


class CronScheduler:
    """One claim per UTC minute across workers sharing the same lease database."""
    def __init__(self,db,*,namespace='default'):
        if not isinstance(namespace,str) or not 1<=len(namespace)<=120:
            raise ValueError('Invalid scheduler namespace')
        self.leases=Leases(db)
        self.namespace=namespace
        self.tasks={}

    def cron(self,name,expression,callback,*,timezone_name='UTC',without_overlapping=None,when=None):
        if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,120}',name) or name in self.tasks:
            raise ValueError('Invalid or duplicate task name')
        if not callable(callback) or (when is not None and not callable(when)):
            raise TypeError('Expected task and condition callbacks')
        if without_overlapping is not None and (type(without_overlapping) is not int or not 1<=without_overlapping<=86400):
            raise ValueError('Invalid overlap lease seconds')
        try:zone=ZoneInfo(timezone_name)
        except (KeyError,ValueError,TypeError):
            raise ValueError('Unknown IANA timezone') from None
        self.tasks[name]=Task(name,Cron(expression),zone,callback,without_overlapping,when)
        return callback

    def hourly(self,name,callback,*,minute=0,**options):
        if type(minute) is not int or not 0<=minute<=59:raise ValueError('Invalid minute')
        return self.cron(name,f'{minute} * * * *',callback,**options)

    def daily_at(self,name,clock,callback,**options):
        if not isinstance(clock,str) or not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',clock):
            raise ValueError('Expected HH:MM')
        hour,minute=map(int,clock.split(':'))
        return self.cron(name,f'{minute} {hour} * * *',callback,**options)

    @staticmethod
    def _clock_parts(clock):
        if not isinstance(clock,str) or not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',clock):
            raise ValueError('Expected HH:MM')
        return tuple(map(int,clock.split(':')))

    def every_minutes(self, name, callback, *, interval=1, **options):
        if type(interval) is not int or not 1<=interval<=60 or 60%interval:
            raise ValueError('Interval must divide an hour')
        return self.cron(name,f'*/{interval} * * * *',callback,**options)

    def every_hours(self, name, callback, *, interval=1, minute=0, **options):
        if type(interval) is not int or not 1<=interval<=24 or 24%interval or type(minute) is not int or not 0<=minute<=59:
            raise ValueError('Invalid hour interval')
        return self.cron(name,f'{minute} */{interval} * * *',callback,**options)

    def weekly_on(self, name, weekday, clock, callback, **options):
        if type(weekday) is not int or not 0<=weekday<=6: raise ValueError('Invalid weekday')
        hour,minute=self._clock_parts(clock)
        return self.cron(name,f'{minute} {hour} * * {weekday}',callback,**options)

    def weekdays_at(self, name, clock, callback, **options):
        hour,minute=self._clock_parts(clock)
        return self.cron(name,f'{minute} {hour} * * 1-5',callback,**options)

    def weekends_at(self, name, clock, callback, **options):
        hour,minute=self._clock_parts(clock)
        return self.cron(name,f'{minute} {hour} * * 0,6',callback,**options)

    def monthly_on(self, name, day, clock, callback, **options):
        if type(day) is not int or not 1<=day<=31: raise ValueError('Invalid day')
        hour,minute=self._clock_parts(clock)
        return self.cron(name,f'{minute} {hour} {day} * *',callback,**options)

    def yearly_on(self, name, month, day, clock, callback, **options):
        from datetime import date
        if type(month) is not int or type(day) is not int: raise ValueError('Invalid date')
        date(2000,month,day)
        hour,minute=self._clock_parts(clock)
        return self.cron(name,f'{minute} {hour} {day} {month} *',callback,**options)

    def twice_daily(self, name, first_hour, second_hour, callback, *, minute=0, **options):
        if any(type(hour) is not int or not 0<=hour<=23 for hour in (first_hour,second_hour)) or first_hour==second_hour or type(minute) is not int or not 0<=minute<=59:
            raise ValueError('Invalid daily times')
        hours=','.join(map(str,sorted((first_hour,second_hour))))
        return self.cron(name,f'{minute} {hours} * * *',callback,**options)

    def quarterly_on(self, name, day, clock, callback, **options):
        if type(day) is not int or not 1<=day<=30: raise ValueError('Invalid quarter day')
        hour,minute=self._clock_parts(clock)
        return self.cron(name,f'{minute} {hour} {day} 1,4,7,10 *',callback,**options)

    def due_tasks(self, now):
        if not isinstance(now,datetime) or now.utcoffset() is None: raise ValueError('Expected aware datetime')
        return tuple(task.name for task in self.tasks.values() if task.cron.matches(now.astimezone(task.zone)))

    def describe(self):
        return [{'name':t.name,'expression':t.cron.expression,'timezone':t.zone.key,
                 'overlap_seconds':t.overlap_seconds} for t in self.tasks.values()]

    def _key(self,name):
        raw=json.dumps([self.namespace,name],separators=(',',':'))
        return 'schedule:cron:'+hashlib.sha256(raw.encode()).hexdigest()

    def tick(self,now=None):
        now=datetime.now(timezone.utc) if now is None else now
        if not isinstance(now,datetime) or now.utcoffset() is None:
            raise ValueError('Expected timezone-aware datetime')
        slot=int(now.timestamp())//60
        results=[]
        for task in self.tasks.values():
            if not task.cron.matches(now.astimezone(task.zone)):
                continue
            key=self._key(task.name)
            if not self.leases.acquire(f'{key}:minute:{slot}',86400):
                continue
            # Retain the minute claim even on failure or overlap; no automatic replay.
            owner=None
            state='ran'
            try:
                if task.condition is not None and not task.condition():
                    state='skipped_condition'
                elif task.overlap_seconds is not None:
                    owner=self.leases.acquire(key+':overlap',task.overlap_seconds)
                    if owner is None:state='skipped_overlap'
                if state=='ran':run_scheduled(self,task.callback)
            except Exception:
                state='failed'
            finally:
                if owner is not None:self.leases.release(key+':overlap',owner)
            results.append({'name':task.name,'status':state})
        return results

    def work(self):
        while True:
            for result in self.tick():print(json.dumps(result),flush=True)
            time.sleep(1)


    def names(self):
        return tuple(self.tasks)

    def has(self,name):
        return name in self.tasks

    def count(self):
        return len(self.tasks)

    def forget(self,name):
        return self.tasks.pop(name,None) is not None

    def clear(self):
        self.tasks.clear()

    def task_info(self,name):
        task=self.tasks[name]
        return {"name":name,"expression":task.cron.expression,"timezone":task.zone.key,
                "overlap_seconds":task.overlap_seconds,"conditional":task.condition is not None}

    def reschedule(self,name,expression,*,timezone_name=None):
        from dataclasses import replace
        task=self.tasks[name]
        zone=task.zone if timezone_name is None else ZoneInfo(timezone_name)
        self.tasks[name]=replace(task,cron=Cron(expression),zone=zone)

    def replace_callback(self,name,callback):
        from dataclasses import replace
        if not callable(callback):
            raise TypeError("Expected callback")
        self.tasks[name]=replace(self.tasks[name],callback=callback)

    def register_many(self,definitions):
        from itertools import islice
        rows=list(islice(definitions,129))
        if len(rows)>128:
            raise ValueError("Too many tasks")
        staged=CronScheduler(self.leases.db,namespace=self.namespace)
        staged.tasks=dict(self.tasks)
        for definition in rows:
            staged.cron(**definition)
        self.tasks.update(staged.tasks)
        return len(rows)

    def selected_due_tasks(self,now,names):
        from itertools import islice
        instant=cron_aware(now)
        names=tuple(dict.fromkeys(islice(names,129)))
        if len(names)>128:
            raise ValueError("Too many names")
        return tuple(name for name in names if self.tasks[name].cron.matches(instant.astimezone(self.tasks[name].zone)))



def cron_aware(instant):
    if not isinstance(instant,datetime) or instant.utcoffset() is None:raise ValueError("Aware datetime required")
    return instant.astimezone(timezone.utc)

def cron_scan_budget(minutes):
    if type(minutes) is not int or not 1<=minutes<=527040:raise ValueError("Invalid scan budget")
    return minutes

def cron_occurrences(expression,zone,start,*,minutes=1440,limit=100):
    from datetime import timedelta
    cron=Cron(expression);zone=ZoneInfo(zone)
    instant=cron_aware(start).replace(second=0,microsecond=0)+timedelta(minutes=1)
    cron_scan_budget(minutes)
    if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid occurrence limit")
    results=[]
    for _ in range(minutes):
        if cron.matches(instant.astimezone(zone)):
            results.append(instant)
            if len(results)>=limit:break
        instant+=timedelta(minutes=1)
    return tuple(results)

def cron_next_occurrence(expression,zone,start,*,minutes=1440):
    return next(iter(cron_occurrences(expression,zone,start,minutes=minutes,limit=1)),None)

def cron_task_forecast(scheduler,name,start,*,minutes=1440,limit=100):
    task=scheduler.tasks[name]
    return cron_occurrences(task.cron.expression,task.zone.key,start,minutes=minutes,limit=limit)

def cron_fleet_forecast(scheduler,start,*,minutes=1440,limit=100):
    if len(scheduler.tasks)>100 or cron_scan_budget(minutes)*len(scheduler.tasks)>2000000:raise ValueError("Forecast budget exceeded")
    rows=[(name,instant) for name in scheduler.tasks for instant in cron_task_forecast(scheduler,name,start,minutes=minutes,limit=limit)]
    return tuple(sorted(rows,key=lambda v:(v[1],v[0]))[:limit])

def cron_collision_report(scheduler,start,*,minutes=1440,limit=100):
    grouped={}
    for name,instant in cron_fleet_forecast(scheduler,start,minutes=minutes,limit=limit):
        grouped.setdefault(instant,[]).append(name)
    return {instant:tuple(names) for instant,names in grouped.items() if len(names)>1}

def cron_due_in_window(scheduler,start,end,*,limit=100):
    start,end=cron_aware(start),cron_aware(end)
    if end<start:raise ValueError("Invalid forecast window")
    minutes=int((end-start.replace(second=0,microsecond=0)).total_seconds()//60)
    if not minutes:return ()
    return cron_fleet_forecast(scheduler,start,minutes=minutes,limit=limit)

def cron_forecast_document(scheduler,start,**options):
    return tuple({"name":name,"utc":instant.isoformat(),"local":instant.astimezone(scheduler.tasks[name].zone).isoformat()} for name,instant in cron_fleet_forecast(scheduler,start,**options))

def cron_authorized_forecast(scheduler,start,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,name) is not True for name in scheduler.tasks):raise PermissionError("Forecast denied")
    return cron_forecast_document(scheduler,start,**options)
