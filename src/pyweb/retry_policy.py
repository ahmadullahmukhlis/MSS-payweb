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
