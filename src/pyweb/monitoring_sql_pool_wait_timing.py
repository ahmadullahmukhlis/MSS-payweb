from time import monotonic
from contextlib import contextmanager
@contextmanager
def observed_connection(db,record,*,clock=monotonic):
    start=clock()
    try:conn=db.engine.connect()
    except Exception:
        try:record({"outcome":"failed","seconds":max(0,clock()-start)})
        except Exception:pass
        raise
    try:
        try:record({"outcome":"acquired","seconds":max(0,clock()-start)})
        except Exception:pass
        yield conn
    finally:conn.close()
