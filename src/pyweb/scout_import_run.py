"""Run a bounded number of confirmed import batches without losing the resume position."""
from .scout_import import ModelImport,wait_task
import httpx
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

from .scout_import_checkpoint import validate_checkpoint
from .orm_tools import sync_call

class ImportInterrupted(RuntimeError):
    def __init__(self,progress):
        super().__init__("Import interrupted; resume from last persisted checkpoint")
        self.progress=progress

def import_run_options(after,limit,max_batches):
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500 or type(max_batches) is not int or not 1<=max_batches<=20:
        raise ValueError("Invalid import budget")
    return after,limit,max_batches

def import_progress_start(after=0):
    import_run_options(after,100,1)
    return {"indexed":0,"finished":False,"next_after":after,"tasks":[],"batches":0}

def import_progress_validate(progress):
    if not isinstance(progress,dict) or set(progress)!={"indexed","finished","next_after","tasks","batches"} or type(progress["indexed"]) is not int or not 0<=progress["indexed"]<=500000 or type(progress["finished"]) is not bool or type(progress["batches"]) is not int or not 0<=progress["batches"]<=1000:
        raise ValueError("Invalid import progress")
    cursor=progress["next_after"]
    if progress["finished"]!=(cursor is None) or cursor is not None and (type(cursor) is not int or not 0<=cursor<2**63):
        raise ValueError("Invalid progress cursor")
    if progress["indexed"]>500*progress["batches"] or progress["finished"] and progress["batches"]==0:
        raise ValueError("Invalid progress counts")
    tasks=progress["tasks"]
    if not isinstance(tasks,list) or len(tasks)>progress["batches"] or len(tasks)>progress["indexed"] or any(type(t) is not int or not 0<=t<2**63 for t in tasks):
        raise ValueError("Invalid task inventory")
    return {**progress,"tasks":list(tasks)}

def import_progress_advance(progress,checkpoint):
    current=import_progress_validate(progress);row=validate_checkpoint(checkpoint)
    if current["finished"] or current["batches"]>=1000 or row["next_after"] is not None and row["next_after"]<=current["next_after"]:
        raise ValueError("Invalid cursor progression")
    return import_progress_validate({"indexed":current["indexed"]+row["indexed"],"finished":row["finished"],"next_after":row["next_after"],"tasks":current["tasks"]+([row["task"]] if row["task"] is not None else []),"batches":current["batches"]+1})

def confirmed_import_wait(engine,task,*,wait=wait_task):
    if not callable(wait): raise TypeError("Task waiter required")
    result=sync_call(wait,engine,task)
    if result is not None and result is not True: raise RuntimeError("Task not acknowledged")
    # Legacy waiters may signal success by returning None.
    return True

def run_import_progress(importer,principal,*,progress=None,after=0,limit=100,max_batches=10,wait=wait_task,persist=None):
    if not isinstance(importer,ModelImport) or not callable(wait) or (persist is not None and not callable(persist)):
        raise TypeError("Importer and callbacks required")
    import_run_options(after,limit,max_batches)
    current=import_progress_start(after) if progress is None else import_progress_validate(progress)
    if current["finished"]: return current
    for _ in range(max_batches):
        if current["batches"]>=1000: raise ValueError("Progress budget exceeded")
        try:
            row=import_checkpoint(importer,principal,after=current["next_after"],limit=limit,wait=lambda e,t:confirmed_import_wait(e,t,wait=wait),require_ack=True)
            candidate=import_progress_advance(current,row)
            if persist is not None and sync_call(persist,import_progress_validate(candidate)) is not True:
                raise RuntimeError("Checkpoint persistence not acknowledged")
        except (ValueError,TypeError,PermissionError,RuntimeError,OSError,httpx.HTTPError) as exc:
            raise ImportInterrupted(import_progress_validate(current)) from exc
        current=candidate
        if current["finished"]: break
    return current

def resume_import_progress(importer,principal,progress,**options):
    current=import_progress_validate(progress)
    if current["finished"]: raise ValueError("Import already finished")
    return run_import_progress(importer,principal,progress=current,**options)

def import_progress_digest(progress):
    import hashlib,json
    return hashlib.sha256(json.dumps(import_progress_validate(progress),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def resume_verified_import(importer,principal,progress,*,expected_digest,**options):
    import hmac
    if not isinstance(expected_digest,str) or not expected_digest.isascii() or not hmac.compare_digest(import_progress_digest(progress),expected_digest):
        raise ValueError("Checkpoint changed")
    return resume_import_progress(importer,principal,progress,**options)

def require_import_completed(progress):
    row=import_progress_validate(progress)
    if not row["finished"]: raise RuntimeError("Import incomplete")
    return row
