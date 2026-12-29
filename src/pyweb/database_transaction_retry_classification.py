from sqlalchemy.exc import DBAPIError
from inspect import iscoroutinefunction

def _sync_callback(fn):
    return callable(fn) and not iscoroutinefunction(fn) and not iscoroutinefunction(getattr(fn,"__call__",None))

def transaction_retry_reason(error,*,retry_lock_unavailable=False, mysql=False):
    if type(mysql) is not bool:raise ValueError('Invalid MySQL policy')
    if type(retry_lock_unavailable) is not bool:raise ValueError("Invalid retry policy")
    if not isinstance(error,DBAPIError) or error.connection_invalidated:return None
    original=error.orig
    code=sqlstate(error)
    if code is not None and code.startswith("08"):return None
    if mysql:
        args=getattr(original,"args",())
        number=args[0] if args else None
        if type(number) is int and number==1213:return "deadlock"
        if retry_lock_unavailable and type(number) is int and number==1205:return "lock_unavailable"
    if code=="40001":return "serialization_failure"
    if code=="40P01":return "deadlock"
    if retry_lock_unavailable and code=="55P03":return "lock_unavailable"
    return None

def retryable_transaction_error(error,*,retry_lock_unavailable=False,mysql=False):
    return transaction_retry_reason(error,retry_lock_unavailable=retry_lock_unavailable,mysql=mysql) is not None

def sqlstate(error):
    import re
    if not isinstance(error,DBAPIError):return None
    value=getattr(error.orig,"sqlstate",None) or getattr(error.orig,"pgcode",None)
    return value if isinstance(value,str) and re.fullmatch("[A-Z0-9]{5}",value) else None

def sqlstate_class(error):
    value=sqlstate(error)
    return value[:2] if value is not None else None

def serialization_failure(error):
    return sqlstate(error)=="40001"

def deadlock_failure(error):
    return sqlstate(error)=="40P01"

def integrity_failure(error):
    return sqlstate_class(error)=="23"

def connection_failure(error):
    return isinstance(error,DBAPIError) and (error.connection_invalidated or sqlstate_class(error)=="08")

def error_category(error):
    if connection_failure(error):return "connection"
    if serialization_failure(error):return "serialization"
    if deadlock_failure(error):return "deadlock"
    if integrity_failure(error):return "integrity"
    return "other"

def retry_decision(error,*,attempt,max_attempts):
    if type(attempt) is not int or type(max_attempts) is not int or not 1<=attempt<=max_attempts<=20:raise ValueError("Invalid attempts")
    eligible=retryable_transaction_error(error)
    return {"retry":eligible and attempt<max_attempts,"category":error_category(error),"remaining":max_attempts-attempt}

def retry_report(error):
    return {"sqlstate":sqlstate(error),"category":error_category(error),"retryable":retryable_transaction_error(error)}

def require_retryable(error):
    if not retryable_transaction_error(error):raise error
    return True


def retry_delay(attempt,*,base=.05,cap=1.0):
    from math import isfinite
    if type(attempt) is not int or not 1<=attempt<=20 or any(type(x) not in (int,float) or not isfinite(x) for x in (base,cap)) or not 0<=base<=cap<=60: raise ValueError('Invalid retry delay')
    return min(cap,base*2**(attempt-1))


def retry_schedule(attempts,*,base=.05,cap=1.0):
    if type(attempts) is not int or not 1<=attempts<=20: raise ValueError('Invalid attempts')
    retry_delay(1,base=base,cap=cap)
    return tuple(retry_delay(i,base=base,cap=cap) for i in range(1,attempts))


def retry_wait_budget(attempts,*,base=.05,cap=1.0):
    return sum(retry_schedule(attempts,base=base,cap=cap))


def sqlite_retry_reason(error,*,retry_lock_unavailable=False):
    """Retry only SQLite BUSY-family conflicts, and only when opted in.

    SQLITE_LOCKED, I/O errors and ambiguous connection failures are not
    retryable here. A retry must use a fresh transaction.
    """
    import sqlite3
    if type(retry_lock_unavailable) is not bool:raise ValueError("Invalid retry policy")
    if not retry_lock_unavailable or not isinstance(error,DBAPIError) or error.connection_invalidated:
        return None
    original=error.orig
    if not isinstance(original,sqlite3.Error):return None
    code=getattr(original,"sqlite_errorcode",None)
    if type(code) is int and code>=0 and code&255==sqlite3.SQLITE_BUSY:
        return "lock_unavailable"
    return None


def retry_decision_for_dialect(error,dialect,*,attempt,max_attempts,retry_lock_unavailable=False):
    if type(retry_lock_unavailable) is not bool:raise ValueError("Invalid retry policy")
    if dialect not in ('postgresql','mysql','mariadb','sqlite') or type(attempt) is not int or type(max_attempts) is not int or not 1<=attempt<=max_attempts<=20: raise ValueError('Invalid retry policy')
    reason=(sqlite_retry_reason(error,retry_lock_unavailable=retry_lock_unavailable)
            if dialect=="sqlite" else transaction_retry_reason(error,mysql=dialect in ('mysql','mariadb'),
                 retry_lock_unavailable=retry_lock_unavailable))
    return {'retry':reason is not None and attempt<max_attempts,'reason':reason,'remaining':max_attempts-attempt}


def retry_budget_decision(error,dialect,*,attempt,max_attempts,spent,maximum_wait,base=.05,cap=1.0,retry_lock_unavailable=False):
    from math import isfinite
    if any(type(x) not in (int,float) or not isfinite(x) for x in (spent,maximum_wait)) or not 0<=spent<=maximum_wait: raise ValueError('Invalid wait budget')
    retry_delay(1,base=base,cap=cap)
    result=retry_decision_for_dialect(error,dialect,attempt=attempt,max_attempts=max_attempts,retry_lock_unavailable=retry_lock_unavailable);delay=retry_delay(attempt,base=base,cap=cap) if result['retry'] else 0
    return {**result,'retry':result['retry'] and spent+delay<=maximum_wait,'delay':delay}


def mysql_error_number(error):
    if not isinstance(error,DBAPIError): return None
    args=getattr(error.orig,'args',())
    return args[0] if args and type(args[0]) is int else None


def is_lock_unavailable(error,*,mysql=False):
    if type(mysql) is not bool: raise ValueError('Invalid dialect flag')
    return transaction_retry_reason(error,mysql=mysql,retry_lock_unavailable=True)=='lock_unavailable'


def retryable_for_dialect(error,dialect,*,retry_lock_unavailable=False):
    return retry_decision_for_dialect(error,dialect,attempt=1,max_attempts=2,retry_lock_unavailable=retry_lock_unavailable)['retry']


def run_retry_transaction(db,callback,*,attempts=3,base=.05,cap=1.0,maximum_wait=10,sleep=None,retry_lock_unavailable=False):
    document=retry_policy_document(attempts=attempts,base=base,cap=cap,maximum_wait=maximum_wait,retry_lock_unavailable=retry_lock_unavailable)
    return run_policy_transaction(db,callback,document,sleep=sleep)

def retry_policy_document(*,attempts=3,base=.05,cap=1.0,maximum_wait=10,retry_lock_unavailable=False):
    from math import isfinite
    retry_schedule(attempts,base=base,cap=cap)
    if type(maximum_wait) not in (int,float) or not isfinite(maximum_wait) or maximum_wait<0 or type(retry_lock_unavailable) is not bool: raise ValueError('Invalid retry policy')
    return {'attempts':attempts,'base':base,'cap':cap,'maximum_wait':maximum_wait,'retry_lock_unavailable':retry_lock_unavailable}

def retry_policy_validate(document):
    if not isinstance(document,dict) or set(document)!={'attempts','base','cap','maximum_wait','retry_lock_unavailable'}: raise ValueError('Invalid retry document')
    return retry_policy_document(**document)

def retry_policy_decision(error,dialect,document,*,attempt,spent=0):
    from math import isfinite
    p=retry_policy_validate(document)
    if type(spent) not in (int,float) or not isfinite(spent) or spent<0: raise ValueError('Invalid elapsed wait')
    row=retry_decision_for_dialect(error,dialect,attempt=attempt,max_attempts=p['attempts'],retry_lock_unavailable=p['retry_lock_unavailable'])
    delay=retry_delay(attempt,base=p['base'],cap=p['cap']) if row['retry'] else 0
    return {**row,'retry':row['retry'] and spent+delay<=p['maximum_wait'],'delay':delay}

def retry_policy_wait_schedule(document):
    p=retry_policy_validate(document);spent=0;rows=[]
    for delay in retry_schedule(p['attempts'],base=p['base'],cap=p['cap']):
        if spent+delay>p['maximum_wait']: break
        rows.append(delay);spent+=delay
    return tuple(rows)

def retry_policy_attempt_capacity(document):
    return 1+len(retry_policy_wait_schedule(document))

def retry_policy_report(document):
    p=retry_policy_validate(document);rows=retry_policy_wait_schedule(p)
    return {'attempts':p['attempts'],'effective_attempts':1+len(rows),'wait_seconds':sum(rows)}

def retry_policy_restrict(before,after):
    a,b=map(retry_policy_validate,(before,after))
    if b['attempts']>a['attempts'] or b['maximum_wait']>a['maximum_wait'] or b['retry_lock_unavailable'] and not a['retry_lock_unavailable']: raise ValueError('Retry expansion denied')
    return b

def run_policy_transaction(db,callback,document,*,sleep=None,on_retry=None):
    import time
    from .orm_tools import sync_call
    p=retry_policy_validate(document)
    if not _sync_callback(callback) or sleep is not None and not _sync_callback(sleep) or on_retry is not None and not _sync_callback(on_retry):raise TypeError("Invalid synchronous callbacks")
    dialect=db.engine.dialect.name
    if dialect not in ("postgresql","mysql","mariadb","sqlite"):raise ValueError("Invalid database dialect")
    wait=time.sleep if sleep is None else sleep;spent=0
    for attempt in range(1,p['attempts']+1):
        try:
            with db.transaction() as session: return sync_call(callback,session)
        except DBAPIError as exc:
            row=retry_policy_decision(exc,dialect,p,attempt=attempt,spent=spent)
            if not row['retry']: raise
            if on_retry is not None: sync_call(on_retry,{'attempt':attempt,'reason':row['reason'],'delay':row['delay']})
            sync_call(wait,row['delay']);spent+=row['delay']

def retry_observation_report(rows):
    from collections import Counter
    if not isinstance(rows,(tuple,list)) or len(rows)>19 or any(not isinstance(v,dict) or set(v)!={'attempt','reason','delay'} or type(v['attempt']) is not int or not 1<=v['attempt']<=19 or v['reason'] not in ('serialization_failure','deadlock','lock_unavailable') or type(v['delay']) not in (int,float) or not 0<=v['delay']<=60 for v in rows): raise ValueError('Invalid observations')
    return {'retries':len(rows),'reasons':dict(Counter(v['reason'] for v in rows)),'wait_seconds':sum(v['delay'] for v in rows)}

def retry_observed_transaction(db,callback,document,*,sleep=None):
    rows=[];value=run_policy_transaction(db,callback,document,sleep=sleep,on_retry=rows.append)
    return {'value':value,'report':retry_observation_report(rows)}
