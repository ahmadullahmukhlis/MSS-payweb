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
