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
