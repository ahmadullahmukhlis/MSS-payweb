from contextlib import contextmanager
from sqlalchemy import event

@contextmanager
def query_budget(connection,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid query budget")
    stats={"count":0}
    def observe(*args):
        stats["count"]+=1
        if stats["count"]>maximum:raise RuntimeError("Query budget exceeded")
    event.listen(connection,"before_cursor_execute",observe)
    try:yield stats
    finally:event.remove(connection,"before_cursor_execute",observe)
