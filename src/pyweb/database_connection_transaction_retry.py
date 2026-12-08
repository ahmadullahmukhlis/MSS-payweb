from sqlalchemy.exc import DBAPIError
import time
def run_transaction(db,callback,*,attempts=3,sleep=time.sleep):
    if type(attempts) is not int or not 1<=attempts<=5:raise ValueError("Invalid attempt limit")
    if db.engine.dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    for index in range(attempts):
        try:
            with db.transaction() as session:return callback(session)
        except DBAPIError as exc:
            code=getattr(exc.orig,"sqlstate",None) or getattr(exc.orig,"pgcode",None)
            if code not in ("40001","40P01") or index+1==attempts:raise
            sleep(min(0.05*2**index,1))
