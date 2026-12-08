import shutil

def capacity(storage,*,minimum_free_bytes=0):
    if type(minimum_free_bytes) is not int or minimum_free_bytes<0:raise ValueError("Invalid threshold")
    total,used,free=shutil.disk_usage(storage.root)
    return {"total":total,"used":used,"free":free,"ready":free>=minimum_free_bytes}
