"""Bounded retry policy for synchronous HTTP transports."""
from dataclasses import dataclass
from time import sleep
from typing import Callable
from math import isfinite
@dataclass(frozen=True)
class RetryPolicy:
    attempts:int=3
    delay:float=0.25
    maximum_delay:float=5.0
    statuses:frozenset[int]=frozenset({429,502,503,504})
    methods:frozenset[str]=frozenset({"GET","HEAD","OPTIONS"})
    respect_retry_after:bool=False
    def __post_init__(self):
        if type(self.attempts) is not int or not 1<=self.attempts<=20 or any(type(v) not in (int,float) or not isfinite(v) for v in (self.delay,self.maximum_delay)) or not 0<=self.delay<=self.maximum_delay<=300 or type(self.respect_retry_after) is not bool: raise ValueError("Invalid retry configuration")
        if not isinstance(self.statuses,(set,frozenset)) or any(type(v) is not int or not 400<=v<=599 for v in self.statuses): raise ValueError("Invalid retry statuses")
        if not isinstance(self.methods,(set,frozenset)) or any(not isinstance(v,str) or not v.isascii() or not v.isalpha() or v!=v.upper() for v in self.methods): raise ValueError("Invalid retry methods")
        object.__setattr__(self,"statuses",frozenset(self.statuses))
        object.__setattr__(self,"methods",frozenset(self.methods))
    def execute(self,method:str,send:Callable,*,wait:Callable=sleep):
        if not isinstance(method,str) or not callable(send) or not callable(wait): raise ValueError("Invalid retry operation")
        for attempt in range(self.attempts):
            response=send()
            if method.upper() not in self.methods or response.status_code not in self.statuses or attempt+1==self.attempts: return response
            delay=min(self.maximum_delay,self.delay*2**attempt)
            if self.respect_retry_after:
                raw=getattr(response,"headers",{}).get("Retry-After","")
                if isinstance(raw,str) and 1<=len(raw)<=9 and raw.isascii() and raw.isdecimal(): delay=min(self.maximum_delay,max(delay,int(raw)))
            response.close()
            wait(delay)
