from dataclasses import dataclass
from datetime import datetime,timedelta,timezone

@dataclass(frozen=True)
class DeliveryAttempt:
    attempt:int
    attempted_at:datetime
    succeeded:bool
    def __post_init__(self):
        if type(self.attempt) is not int or self.attempt<1 or self.attempted_at.utcoffset() is None or type(self.succeeded) is not bool: raise ValueError("Invalid attempt")
    def retry_at(self, delay, *, maximum_attempts):
        if type(maximum_attempts) is not int or maximum_attempts<1 or not isinstance(delay,timedelta) or delay<timedelta(0): raise ValueError("Invalid retry settings")
        if self.succeeded or self.attempt>=maximum_attempts: return None
        return self.attempted_at.astimezone(timezone.utc)+delay

    def retry_with_backoff(self,*,base_seconds=1,cap_seconds=60,maximum_attempts=5):
        if type(base_seconds) is not int or type(cap_seconds) is not int or not 1<=base_seconds<=cap_seconds<=86400 or type(maximum_attempts) is not int or not 1<=maximum_attempts<=100:
            raise ValueError("Invalid retry settings")
        if self.succeeded or self.attempt>=maximum_attempts:return None
        delay=min(cap_seconds,base_seconds*2**min(17,self.attempt-1))
        return self.retry_at(timedelta(seconds=delay),maximum_attempts=maximum_attempts)
