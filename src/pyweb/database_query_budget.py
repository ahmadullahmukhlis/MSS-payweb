from contextlib import contextmanager
from sqlalchemy import event

@contextmanager
def query_budget(connection,maximum,*,enforce=True):
    if type(maximum) is not int or not 0<=maximum<=2**31-1 or type(enforce) is not bool:raise ValueError("Invalid query budget")
    stats={"count":0}
    count=0
    def observe(*args):
        nonlocal count
        count+=1
        stats["count"]=count
        if enforce and count>maximum:raise RuntimeError("Query budget exceeded")
    event.listen(connection,"before_cursor_execute",observe)
    try:yield stats
    finally:event.remove(connection,"before_cursor_execute",observe)
