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


def assert_query_at_most(stats,maximum):
    if stats['count']>validate_budget(maximum): raise AssertionError('Query budget exceeded')
    return True


def assert_query_at_least(stats,minimum):
    if stats['count']<validate_budget(minimum): raise AssertionError('Too few queries')
    return True


def assert_query_range(stats,minimum,maximum):
    if validate_budget(minimum)>validate_budget(maximum): raise ValueError('Reversed bounds')
    return assert_query_at_least(stats,minimum) and assert_query_at_most(stats,maximum)


def query_category_counts(stats):
    rows=stats['categories']
    if not isinstance(rows,dict) or any(type(v) is not int or v<0 for v in rows.values()) or sum(rows.values())!=stats['count']: raise ValueError('Invalid query categories')
    return dict(rows)


def assert_query_categories(stats,expected):
    if query_category_counts(stats)!=expected: raise AssertionError('Unexpected query categories')
    return True


def query_budget_utilization(stats,maximum):
    validate_budget(maximum)
    return stats['count']/maximum if maximum else None


def query_budget_observed(connection,maximum,callback):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError('Expected callback')
    with query_budget(connection,maximum,enforce=False) as stats: result=sync_call(callback)
    return result,budget_report(stats,maximum)


def query_category_budget(connection,limits,*,maximum=10000):
    if not isinstance(limits,dict) or len(limits)>20 or any(statement_category(k)!=k and k!='OTHER' for k in limits): raise ValueError('Invalid categories')
    validate_budget(maximum)
    for value in limits.values(): validate_budget(value)
    @contextmanager
    def scope():
        stats={'count':0,'categories':{}}
        def observe(conn,cursor,statement,parameters,context,executemany):
            key=statement_category(statement);stats['count']+=1;stats['categories'][key]=stats['categories'].get(key,0)+1
            if stats['count']>maximum or key in limits and stats['categories'][key]>limits[key]: raise RuntimeError('Query category budget exceeded')
        event.listen(connection,'before_cursor_execute',observe)
        try: yield stats
        finally: event.remove(connection,'before_cursor_execute',observe)
    return scope()


def query_budget_compare(previous,current):
    return {'count':query_delta(previous['count'],current['count'])}


def query_budget_gate(connection,maximum,callback):
    result,report=query_budget_observed(connection,maximum,callback)
    if report['exceeded']: raise AssertionError('Query budget exceeded')
    return result

def query_checkpoint(stats):
    return validate_budget(stats['count'])

def queries_since(stats,checkpoint):
    return query_delta(checkpoint,query_checkpoint(stats))

def query_category_count(stats,category):
    if category not in ('SELECT','INSERT','UPDATE','DELETE','CREATE','ALTER','DROP','WITH','PRAGMA','OTHER'): raise ValueError('Invalid category')
    return query_category_counts(stats).get(category,0)

def query_category_remaining(stats,category,maximum):
    return max(0,validate_budget(maximum)-query_category_count(stats,category))

def query_category_overruns(stats,limits):
    if not isinstance(limits,dict) or len(limits)>20: raise ValueError('Invalid limits')
    return {k:max(0,query_category_count(stats,k)-validate_budget(v)) for k,v in limits.items()}

def assert_query_category_at_most(stats,category,maximum):
    if query_category_count(stats,category)>validate_budget(maximum): raise AssertionError('Query category exceeded')
    return True

def assert_query_category_absent(stats,category):
    return assert_query_category_at_most(stats,category,0)

def query_category_delta(before,after):
    a,b=map(query_category_counts,(before,after))
    return {k:query_delta(a.get(k,0),b.get(k,0)) for k in sorted(a.keys()|b.keys())}

def query_category_report(stats,limits):
    over=query_category_overruns(stats,limits)
    return {'counts':query_category_counts(stats),'remaining':{k:query_category_remaining(stats,k,v) for k,v in limits.items()},'overruns':over,'valid':not any(over.values())}

def query_category_gate(connection,limits,callback,*,maximum=10000):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError('Expected callback')
    with query_category_budget(connection,limits,maximum=maximum) as stats: result=sync_call(callback)
    return result,query_category_report(stats,limits)

def query_latency_limit(value):
    from math import isfinite
    if type(value) not in (int,float) or not isfinite(value) or value<0:raise ValueError("Invalid duration budget")
    return value

@contextmanager
def query_latency_observe(connection,*,maximum=1000,clock=None):
    from time import monotonic
    validate_budget(maximum);clock=clock or monotonic
    rows=[];starts={}
    def before(conn,cursor,statement,parameters,context,executemany):
        if len(rows)+len(starts)>=maximum:raise RuntimeError("Query observation budget exceeded")
        starts[id(context)]=(clock(),statement_category(statement))
    def after(conn,cursor,statement,parameters,context,executemany):
        start,category=starts.pop(id(context))
        rows.append({"category":category,"seconds":query_latency_limit(clock()-start)})
    event.listen(connection,"before_cursor_execute",before)
    event.listen(connection,"after_cursor_execute",after)
    try:yield rows
    finally:
        event.remove(connection,"before_cursor_execute",before);event.remove(connection,"after_cursor_execute",after)

def query_latency_total(rows):
    return sum(query_latency_limit(r["seconds"]) for r in rows)

def query_latency_maximum(rows):
    return max((query_latency_limit(r["seconds"]) for r in rows),default=0)

def query_latency_slow(rows,threshold):
    threshold=query_latency_limit(threshold)
    return tuple(r for r in rows if query_latency_limit(r["seconds"])>threshold)

def query_latency_categories(rows):
    result={}
    for row in rows:
        key=row["category"];result[key]=result.get(key,0)+query_latency_limit(row["seconds"])
    return result

def query_latency_report(rows,*,threshold=1):
    rows=tuple(rows)
    return {"count":len(rows),"total_seconds":query_latency_total(rows),"max_seconds":query_latency_maximum(rows),"slow_count":len(query_latency_slow(rows,threshold)),"categories":query_latency_categories(rows)}

def query_latency_require(rows,*,total_limit,single_limit):
    report=query_latency_report(rows,threshold=single_limit)
    if report["total_seconds"]>query_latency_limit(total_limit) or report["max_seconds"]>query_latency_limit(single_limit):raise AssertionError("Query latency budget exceeded")
    return report

def query_latency_run(connection,callback,*,maximum=1000,clock=None):
    from .orm_tools import sync_call
    with query_latency_observe(connection,maximum=maximum,clock=clock) as rows:result=sync_call(callback)
    return result,query_latency_report(rows)

def query_latency_gate(connection,callback,*,total_limit,single_limit,maximum=1000,clock=None):
    from .orm_tools import sync_call
    with query_latency_observe(connection,maximum=maximum,clock=clock) as rows:result=sync_call(callback)
    return result,query_latency_require(rows,total_limit=total_limit,single_limit=single_limit)
