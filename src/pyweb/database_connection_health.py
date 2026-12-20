from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
import time
from math import isfinite

def readiness(db,*,clock=time.monotonic,max_elapsed_ms=None):
    if not callable(clock) or (max_elapsed_ms is not None and (type(max_elapsed_ms) not in (int,float) or not 0<=max_elapsed_ms<=86400000)):raise ValueError("Invalid readiness policy")
    def stamp():
        try:
            value=clock()
            if type(value) in (int,float) and isfinite(value):return value
        except Exception:pass
        return None
    started=stamp()
    try:
        with db.engine.connect() as connection:
            ready=connection.scalar(text("SELECT 1"))==1
    except SQLAlchemyError:
        ready=False
    ended=stamp()
    elapsed=None
    if started is not None and ended is not None:
        try:
            value=max(0,ended-started)*1000
            if isfinite(value):elapsed=round(value,3)
        except (OverflowError,ValueError):pass
    if max_elapsed_ms is not None:
        ready=ready and elapsed is not None and elapsed<=max_elapsed_ms
    return {"ready":ready,"elapsed_ms":elapsed}
