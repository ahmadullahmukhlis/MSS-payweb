from collections import deque
from collections.abc import Mapping

def dispatch_plan(backlogs, *, limit):
    if not isinstance(backlogs,Mapping) or type(limit) is not int or not 0<=limit<=100000:
        raise ValueError("Invalid dispatch configuration")
    if any(not isinstance(name,str) or not name or type(count) is not int or count<0 for name,count in backlogs.items()):
        raise ValueError("Invalid backlog")
    pending=deque((name,count) for name,count in backlogs.items() if count)
    result=[]
    while pending and len(result)<limit:
        name,count=pending.popleft()
        result.append(name)
        if count>1: pending.append((name,count-1))
    return tuple(result)
