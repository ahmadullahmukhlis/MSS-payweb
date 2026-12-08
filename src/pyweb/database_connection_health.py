from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
import time

def readiness(db,*,clock=time.monotonic):
    started=clock()
    try:
        with db.engine.connect() as connection:
            ready=connection.scalar(text("SELECT 1"))==1
    except SQLAlchemyError:
        ready=False
    return {"ready":ready,"elapsed_ms":round(max(0,clock()-started)*1000,3)}
