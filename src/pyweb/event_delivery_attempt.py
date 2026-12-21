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


def attempt_document(attempt):
    return {'attempt':attempt.attempt,'attempted_at':attempt.attempted_at.astimezone(timezone.utc).isoformat(),'succeeded':attempt.succeeded}


def attempt_from_document(row):
    if not isinstance(row,dict) or set(row)!={'attempt','attempted_at','succeeded'} or not isinstance(row['attempted_at'],str) or len(row['attempted_at'])>64: raise ValueError('Invalid attempt document')
    return DeliveryAttempt(row['attempt'],datetime.fromisoformat(row['attempted_at']),row['succeeded'])


def attempt_terminal(attempt,maximum_attempts):
    attempt.retry_at(timedelta(0),maximum_attempts=maximum_attempts)
    return attempt.succeeded or attempt.attempt>=maximum_attempts


def attempt_remaining(attempt,maximum_attempts):
    attempt_terminal(attempt,maximum_attempts)
    return 0 if attempt.succeeded else max(0,maximum_attempts-attempt.attempt)


def attempt_next(attempt,instant,*,succeeded=False,maximum_attempts=5):
    if attempt_terminal(attempt,maximum_attempts) or instant.utcoffset() is None or instant.astimezone(timezone.utc)<attempt.attempted_at.astimezone(timezone.utc): raise ValueError('Invalid next attempt')
    return DeliveryAttempt(attempt.attempt+1,instant,succeeded)


def attempt_history(attempts,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid budget')
    rows=tuple(islice(attempts,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,DeliveryAttempt) for v in rows): raise ValueError('Invalid attempts')
    if rows and rows[0].attempt!=1 or any(x.succeeded or y.attempt!=x.attempt+1 or y.attempted_at.astimezone(timezone.utc)<x.attempted_at.astimezone(timezone.utc) for x,y in zip(rows,rows[1:])): raise ValueError('Invalid attempt sequence')
    return rows


def attempt_history_report(attempts):
    rows=attempt_history(attempts)
    return {'attempts':len(rows),'succeeded':bool(rows and rows[-1].succeeded),'elapsed_seconds':(rows[-1].attempted_at.astimezone(timezone.utc)-rows[0].attempted_at.astimezone(timezone.utc)).total_seconds() if rows else 0}


def attempt_due(attempt,now,**policy):
    if now.utcoffset() is None: raise ValueError('Aware clock required')
    retry=attempt.retry_with_backoff(**policy)
    return retry is not None and now.astimezone(timezone.utc)>=retry


def attempt_schedule(attempt,*,deadline=None,**policy):
    if deadline is not None and deadline.utcoffset() is None: raise ValueError('Aware deadline required')
    retry=attempt.retry_with_backoff(**policy)
    return retry if retry is not None and (deadline is None or retry<deadline.astimezone(timezone.utc)) else None


def attempt_dispatch(attempt,now,dispatch,*,deadline=None,**policy):
    from .orm_tools import sync_call
    if not callable(dispatch) or now.utcoffset() is None: raise ValueError('Invalid dispatcher')
    retry=attempt_schedule(attempt,deadline=deadline,**policy)
    if retry is None or now.astimezone(timezone.utc)<retry: return None
    return sync_call(dispatch,attempt.attempt+1)

def attempt_first(attempts):
    rows=attempt_history(attempts)
    return rows[0] if rows else None

def attempt_last(attempts):
    rows=attempt_history(attempts)
    return rows[-1] if rows else None

def attempt_failures(attempts):
    return tuple(row for row in attempt_history(attempts) if not row.succeeded)

def attempt_intervals(attempts):
    rows=attempt_history(attempts)
    return tuple((b.attempted_at.astimezone(timezone.utc)-a.attempted_at.astimezone(timezone.utc)).total_seconds() for a,b in zip(rows,rows[1:]))

def attempt_history_documents(attempts):
    return tuple(attempt_document(row) for row in attempt_history(attempts))

def attempt_history_from_documents(documents):
    return attempt_history(attempt_from_document(row) for row in documents)

def attempt_retry_delay(attempt,**policy):
    retry=attempt.retry_with_backoff(**policy)
    return (retry-attempt.attempted_at.astimezone(timezone.utc)).total_seconds() if retry is not None else None

def attempt_retry_report(attempt,now,*,deadline=None,**policy):
    if not isinstance(now,datetime) or now.utcoffset() is None: raise ValueError("Aware clock required")
    retry=attempt_schedule(attempt,deadline=deadline,**policy)
    return {"attempt":attempt.attempt,"succeeded":attempt.succeeded,"retry_at":retry,"due":retry is not None and now.astimezone(timezone.utc)>=retry}

def attempt_history_append(attempts,instant,*,succeeded=False,maximum_attempts=5):
    rows=attempt_history(attempts)
    if not rows: return (DeliveryAttempt(1,instant,succeeded),)
    return attempt_history((*rows,attempt_next(rows[-1],instant,succeeded=succeeded,maximum_attempts=maximum_attempts)))

def attempt_retry_history(attempts,now,*,deadline=None,**policy):
    rows=attempt_history(attempts)
    return attempt_retry_report(rows[-1],now,deadline=deadline,**policy) if rows else None
