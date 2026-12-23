from dataclasses import dataclass
import math
@dataclass(frozen=True)
class RetryPolicy:
    attempts:int=3
    initial:float=1
    maximum:float=60
    def __post_init__(self):
        if type(self.attempts) is not int or not 1<=self.attempts<=100 or not all(math.isfinite(v) for v in (self.initial,self.maximum)) or not 0<self.initial<=self.maximum:
            raise ValueError("Invalid retry policy")
    def delay(self,failure):
        if type(failure) is not int or not 1<=failure<=self.attempts: raise ValueError("Invalid failure")
        return min(self.maximum,self.initial*2**(failure-1))
    def can_retry(self,failure): return type(failure) is int and 1<=failure<self.attempts
    def schedule(self): return tuple(self.delay(i) for i in range(1,self.attempts))

    def total_delay(self):
        return sum(self.schedule())

    def elapsed_before(self,attempt):
        if type(attempt) is not int or not 1<=attempt<=self.attempts: raise ValueError('Invalid attempt')
        return sum(self.delay(i) for i in range(1,attempt))

    def remaining_delay(self,attempt):
        return self.total_delay()-self.elapsed_before(attempt)

    def within_budget(self,seconds):
        if type(seconds) not in (float,int) or not math.isfinite(seconds) or seconds<0: raise ValueError('Invalid budget')
        return self.total_delay()<=seconds

    def attempts_within(self,seconds):
        if type(seconds) not in (float,int) or not math.isfinite(seconds) or seconds<0: raise ValueError('Invalid budget')
        return sum(self.elapsed_before(a)<=seconds for a in range(1,self.attempts+1))

    def limited(self,seconds):
        from dataclasses import replace
        return replace(self,attempts=self.attempts_within(seconds))

    def jittered(self,failure,random_value):
        if type(random_value) not in (int,float) or not 0<=random_value<=1: raise ValueError('Invalid random fraction')
        return self.delay(failure)*random_value

    def jitter_schedule(self,random_values):
        if not isinstance(random_values,(list,tuple)) or len(random_values)!=self.attempts-1: raise ValueError('Invalid jitter selection')
        return tuple(self.jittered(i,v) for i,v in enumerate(random_values,1))

    def with_attempts(self,attempts):
        from dataclasses import replace
        return replace(self,attempts=attempts)

    def with_bounds(self,initial,maximum):
        from dataclasses import replace
        return replace(self,initial=initial,maximum=maximum)

    def delay_after_attempt(self, attempt):
        if type(attempt) is not int or not 1 <= attempt <= self.attempts:
            raise ValueError("Invalid attempt")
        return self.delay(attempt) if self.can_retry(attempt) else None

    def attempt_offsets(self):
        return tuple(self.elapsed_before(a) for a in range(1, self.attempts + 1))

    def remaining_attempts(self, attempt):
        if type(attempt) is not int or not 1 <= attempt <= self.attempts:
            raise ValueError("Invalid attempt")
        return self.attempts - attempt

    def next_retry_offset(self, attempt):
        delay = self.delay_after_attempt(attempt)
        return self.elapsed_before(attempt) + delay if delay is not None else None

    def execution_budget(self, per_attempt):
        if type(per_attempt) not in (float, int) or not math.isfinite(per_attempt) or per_attempt < 0:
            raise ValueError("Invalid attempt duration")
        return self.total_delay() + self.attempts * per_attempt

    def attempts_fitting(self, budget, per_attempt):
        if type(budget) not in (float, int) or not math.isfinite(budget) or budget < 0:
            raise ValueError("Invalid budget")
        self.execution_budget(per_attempt)
        return sum(self.elapsed_before(a) + a * per_attempt <= budget for a in range(1, self.attempts + 1))

    def equal_jitter(self, failure, fraction):
        delay = self.delay(failure)
        return (delay + self.jittered(failure, fraction)) / 2

    def capped_delay_count(self):
        return sum(d >= self.maximum for d in self.schedule())

    def retry_timeline(self, start):
        if type(start) not in (float, int) or not math.isfinite(start):
            raise ValueError("Invalid start time")
        offsets = tuple(start + v for v in self.attempt_offsets())
        if not all(math.isfinite(v) for v in offsets):
            raise ValueError("Timeline exceeds finite range")
        return offsets

    def can_retry_before(self, attempt, now, deadline):
        if any(type(v) not in (float,int) or not math.isfinite(v) for v in (now, deadline)):
            raise ValueError("Invalid timing")
        delay = self.delay_after_attempt(attempt)
        return delay is not None and now + delay <= deadline

    def minimum_delay(self):
        return min(self.schedule(),default=0)

    def maximum_delay(self):
        return max(self.schedule(),default=0)

    def mean_delay(self):
        return self.total_delay()/max(1,self.attempts-1)

    def budget_report(self,seconds,*,per_attempt=0):
        count=self.attempts_fitting(seconds,per_attempt)
        return {'attempts':count,'complete':count==self.attempts,'required':self.execution_budget(per_attempt)}

    def remaining_schedule(self,attempt):
        self.elapsed_before(attempt)
        return self.schedule()[attempt-1:]

    def delay_range(self,failure):
        return (0,self.delay(failure))

    def attempt_at_offset(self,seconds):
        count=self.attempts_within(seconds)
        return count

    def deadline_schedule(self,start,deadline):
        if type(deadline) not in (int,float) or not math.isfinite(deadline):raise ValueError('Invalid deadline')
        return tuple(v for v in self.retry_timeline(start) if v<=deadline)

    def with_execution_limit(self,budget,per_attempt):
        count=self.attempts_fitting(budget,per_attempt)
        if count==0:raise ValueError('No attempt fits')
        return self.with_attempts(count)

    def as_dict(self):
        return {'attempts':self.attempts,'initial':self.initial,'maximum':self.maximum,'schedule':self.schedule()}
