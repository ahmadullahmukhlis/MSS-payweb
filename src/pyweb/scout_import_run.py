"""Run a bounded number of confirmed import batches without losing the resume position."""
from .scout_import import ModelImport,wait_task
from .scout_import_checkpoint import import_checkpoint
def run_import(importer,principal,*,after=0,limit=100,max_batches=10,wait=wait_task):
    if not isinstance(importer,ModelImport) or not callable(wait):raise TypeError("Importer and waiter required")
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500 or type(max_batches) is not int or not 1<=max_batches<=20:
        raise ValueError("Invalid import budget")
    cursor=after;indexed=0;tasks=[]
    for _ in range(max_batches):
        result=import_checkpoint(importer,principal,after=cursor,limit=limit,wait=wait)
        indexed+=result["indexed"]
        if result["task"] is not None:tasks.append(result["task"])
        if result["finished"]:
            return {"indexed":indexed,"finished":True,"next_after":None,"tasks":tasks}
        next_cursor=result["next_after"]
        if type(next_cursor) is not int or not cursor<next_cursor<2**63:
            raise ValueError("Import cursor did not advance")
        cursor=next_cursor
    return {"indexed":indexed,"finished":False,"next_after":cursor,"tasks":tasks}
