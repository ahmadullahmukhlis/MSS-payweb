"""Advance import cursors only after the search provider confirms a batch."""
from .scout_import import ModelImport,wait_task

def import_checkpoint(importer,principal,*,after=0,limit=100,wait=wait_task):
    if not isinstance(importer,ModelImport) or not callable(wait):
        raise TypeError("ModelImport and task waiter required")
    result=importer.batch(principal,after=after,limit=limit)
    task=result["task"]
    if task is not None:wait(importer.engine,task)
    # A failed/unknown provider task raises; callers retain their prior checkpoint.
    return {"indexed":result["count"],"next_after":result["next_after"],
            "finished":result["next_after"] is None,"task":task}
