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

def validate_budget(maximum):
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid query budget")
    return maximum

def remaining_queries(stats,maximum):
    return max(0,validate_budget(maximum)-stats["count"])

def budget_report(stats,maximum):
    remaining=remaining_queries(stats,maximum)
    return {"count":stats["count"],"maximum":maximum,"remaining":remaining,"exceeded":stats["count"]>maximum}

def assert_query_count(stats,expected):
    if stats["count"]!=validate_budget(expected):raise AssertionError("Unexpected query count")
    return True

@contextmanager
def observe_queries(connection,*,maximum=10000):
    validate_budget(maximum)
    stats={"count":0,"executemany":0}
    def observe(conn,cursor,statement,parameters,context,executemany):
        stats["count"]+=1
        if executemany:stats["executemany"]+=1
        if stats["count"]>maximum:raise RuntimeError("Query observation budget exceeded")
    event.listen(connection,"before_cursor_execute",observe)
    try:yield stats
    finally:event.remove(connection,"before_cursor_execute",observe)

def statement_category(statement):
    import re
    match=re.match(r"\s*([A-Za-z]+)",statement)
    if not match:return "OTHER"
    category=match[1].upper()
    return category if category in ("SELECT","INSERT","UPDATE","DELETE","CREATE","ALTER","DROP","WITH","PRAGMA") else "OTHER"

@contextmanager
def observe_categories(connection,*,maximum=10000):
    validate_budget(maximum)
    stats={"count":0,"categories":{}}
    def observe(conn,cursor,statement,parameters,context,executemany):
        stats["count"]+=1
        if stats["count"]>maximum:raise RuntimeError("Query observation budget exceeded")
        key=statement_category(statement)
        stats["categories"][key]=stats["categories"].get(key,0)+1
    event.listen(connection,"before_cursor_execute",observe)
    try:yield stats
    finally:event.remove(connection,"before_cursor_execute",observe)

def query_delta(before,after):
    if type(before) is not int or type(after) is not int or not 0<=before<=after:raise ValueError("Invalid query checkpoints")
    return after-before

def run_with_budget(connection,maximum,callback):
    if not callable(callback):raise TypeError("Callback required")
    with query_budget(connection,maximum) as stats:result=callback()
    return result,budget_report(stats,maximum)

@contextmanager
def assert_no_queries(connection):
    with query_budget(connection,0) as stats:yield stats
