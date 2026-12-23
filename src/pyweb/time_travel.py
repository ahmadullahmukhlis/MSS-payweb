"""Context-local injectable aware clock for deterministic application tests."""
from contextvars import ContextVar
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone, tzinfo
from zoneinfo import ZoneInfo


def _aware(value):
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Expected timezone-aware datetime")
    return value.astimezone(timezone.utc)


class Clock:
    def __init__(self, source=None):
        if source is not None and not callable(source):
            raise TypeError("Expected clock source")
        self._source = source if source is not None else lambda: datetime.now(timezone.utc)
        self._override = ContextVar("pyweb_clock_override", default=None)

    def now(self, zone=timezone.utc):
        if isinstance(zone, str):
            zone = ZoneInfo(zone)
        if not isinstance(zone, tzinfo):
            raise TypeError("Expected timezone")
        value = self._override.get()
        return _aware(value if value is not None else self._source()).astimezone(zone)

    def timestamp(self):
        return self.now().timestamp()

    def today(self, zone=timezone.utc):
        return self.now(zone).date()

    def frozen(self):
        return self._override.get() is not None

    def freeze(self, instant):
        return self._override.set(_aware(instant))

    def reset(self, token):
        self._override.reset(token)

    @contextmanager
    def at(self, instant):
        token = self.freeze(instant)
        try:
            yield self
        finally:
            self.reset(token)

    @contextmanager
    def travel(self, delta):
        if not isinstance(delta, timedelta):
            raise TypeError("Expected timedelta")
        with self.at(self.now() + delta):
            yield self

    def advance(self, delta):
        if not self.frozen():
            raise RuntimeError("Freeze the clock before advancing")
        if not isinstance(delta, timedelta):
            raise TypeError("Expected timedelta")
        value = self.now() + delta
        self.freeze(value)
        return value

    @contextmanager
    def real_time(self):
        token = self._override.set(None)
        try:
            yield self
        finally:
            self.reset(token)

    def epoch_milliseconds(self):
        return int(self.now().timestamp()*1000)

    def iso_now(self,zone=timezone.utc):
        return self.now(zone).isoformat()

    def seconds_since(self,instant):
        return (self.now()-_aware(instant)).total_seconds()

    def seconds_until(self,instant):
        return -self.seconds_since(instant)

    def has_passed(self,instant):
        return self.seconds_since(instant)>=0

    def deadline(self,delta):
        if not isinstance(delta,timedelta) or delta<timedelta(0): raise ValueError('Expected nonnegative duration')
        return self.now()+delta

    def advance_seconds(self,seconds):
        import math
        if type(seconds) not in (int,float) or not math.isfinite(seconds): raise ValueError('Invalid seconds')
        return self.advance(timedelta(seconds=seconds))

    def fork(self):
        value=self.now()
        return Clock(lambda:value)

    def travel_seconds(self,seconds):
        import math
        if type(seconds) not in (int,float) or not math.isfinite(seconds): raise ValueError('Invalid seconds')
        return self.travel(timedelta(seconds=seconds))

    def snapshot(self,zone=timezone.utc):
        value=self.now(zone)
        return {'iso':value.isoformat(),'timestamp':value.timestamp(),'frozen':self.frozen()}

    def start_of_day(self, zone=timezone.utc):
        value = self.now(zone)
        return value.replace(hour=0, minute=0, second=0, microsecond=0)

    def start_of_next_day(self, zone=timezone.utc):
        value = self.start_of_day(zone)
        return value + timedelta(days=1)

    def start_of_hour(self, zone=timezone.utc):
        return self.now(zone).replace(minute=0, second=0, microsecond=0)

    def start_of_month(self, zone=timezone.utc):
        return self.start_of_day(zone).replace(day=1)

    def start_of_next_month(self, zone=timezone.utc):
        value = self.start_of_month(zone)
        return value.replace(year=value.year + (value.month == 12), month=value.month % 12 + 1)

    def remaining(self, instant):
        return max(timedelta(0), _aware(instant) - self.now())

    def elapsed(self, instant):
        return max(timedelta(0), self.now() - _aware(instant))

    def is_between(self, start, end):
        start, end = _aware(start), _aware(end)
        if start >= end:
            raise ValueError("Invalid time interval")
        return start <= self.now() < end

    def advance_to(self, instant):
        if not self.frozen():
            raise RuntimeError("Freeze the clock before advancing")
        value = _aware(instant)
        if value < self.now():
            raise ValueError("Cannot advance backwards")
        self.freeze(value)
        return value

    @contextmanager
    def at_timestamp(self, seconds):
        import math
        if type(seconds) not in (int, float) or not math.isfinite(seconds):
            raise ValueError("Invalid timestamp")
        with self.at(datetime.fromtimestamp(seconds, tz=timezone.utc)):
            yield self

    def start_of_week(self,zone=timezone.utc,*,first_weekday=0):
        if type(first_weekday) is not int or not 0<=first_weekday<=6:raise ValueError('Invalid weekday')
        value=self.start_of_day(zone)
        return value-timedelta(days=(value.weekday()-first_weekday)%7)

    def start_of_next_week(self,zone=timezone.utc,*,first_weekday=0):
        return self.start_of_week(zone,first_weekday=first_weekday)+timedelta(days=7)

    def start_of_year(self,zone=timezone.utc):
        return self.start_of_day(zone).replace(month=1,day=1)

    def start_of_next_year(self,zone=timezone.utc):
        value=self.start_of_year(zone)
        return value.replace(year=value.year+1)

    def start_of_quarter(self,zone=timezone.utc):
        value=self.start_of_month(zone)
        return value.replace(month=((value.month-1)//3)*3+1)

    def start_of_next_quarter(self,zone=timezone.utc):
        value=self.start_of_quarter(zone)
        return value.replace(year=value.year+(value.month==10),month=(value.month+2)%12+1)

    def start_of_minute(self,zone=timezone.utc):
        return self.now(zone).replace(second=0,microsecond=0)

    def start_of_next_hour(self,zone=timezone.utc):
        value=self.start_of_hour(zone)
        return (value.astimezone(timezone.utc)+timedelta(hours=1)).astimezone(value.tzinfo)

    def at_midnight(self,day,zone=timezone.utc):
        from datetime import date,time
        if type(day) is not date:raise ValueError('Expected date')
        if isinstance(zone,str):zone=ZoneInfo(zone)
        if not isinstance(zone,tzinfo):raise TypeError('Expected timezone')
        return self.at(datetime.combine(day,time.min,tzinfo=zone))

    def advance_to_deadline(self,delta):
        return self.advance_to(self.deadline(delta))
