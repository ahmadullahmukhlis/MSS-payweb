import time
from sqlalchemy.exc import DBAPIError

def transact(db,operation,*,attempts=3,delay=.05,sleep=time.sleep):
    if type(attempts) is not int or not 1<=attempts<=10 or not 0<=delay<=5:
        raise ValueError("Invalid retry configuration")
    for attempt in range(attempts):
        try:
            with db.transaction() as session:
                result=operation(session)
            return result
        except DBAPIError as exc:
            original=exc.orig
            state=getattr(original,"sqlstate",None) or getattr(original,"pgcode",None)
            args=getattr(original,"args",())
            retryable=state in {"40001","40P01"} or bool(args and args[0] in (1205,1213))
            if not retryable or attempt+1==attempts: raise
            sleep(min(5,delay*2**attempt))
