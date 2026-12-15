"""Advance import cursors only after the search provider confirms a batch."""
from .scout_import import ModelImport,wait_task

def import_checkpoint(importer,principal,*,after=0,limit=100,wait=wait_task):
    if not isinstance(importer,ModelImport) or not callable(wait):
        raise TypeError("ModelImport and task waiter required")
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid checkpoint options")
    result=importer.batch(principal,after=after,limit=limit)
    if not isinstance(result,dict) or not {"task","count","next_after"}<=result.keys():
        raise ValueError("Invalid import result")
    task,count,cursor=result["task"],result["count"],result["next_after"]
    if type(count) is not int or not 0<=count<=limit:
        raise ValueError("Invalid import count")
    if count==0:
        if task is not None or cursor is not None:raise ValueError("Invalid empty batch")
    elif type(task) is not int or not 0<=task<2**63:
        raise ValueError("Invalid import task")
    if cursor is not None and (type(cursor) is not int or not after<cursor<2**63 or count!=limit):
        raise ValueError("Invalid checkpoint cursor")
    if task is not None:wait(importer.engine,task)
    # A failed/unknown provider task raises; callers retain their prior checkpoint.
    return {"indexed":result["count"],"next_after":result["next_after"],
            "finished":result["next_after"] is None,"task":task}
