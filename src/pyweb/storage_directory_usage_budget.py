def directory_usage(storage,directory=None,*,max_files=10000):
    if type(max_files) is not int or not 1<=max_files<=100000:raise ValueError("Invalid file budget")
    import os
    root=storage.root if directory is None else storage.path(directory)
    if not root.is_dir():raise NotADirectoryError(root)
    count=total=0
    for parent,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=[name for name in dirs if not (root.__class__(parent)/name).is_symlink()]
        for name in files:
            path=root.__class__(parent)/name
            if path.is_symlink() or not path.is_file():continue
            if count>=max_files:return {"files":count,"bytes":total,"truncated":True}
            count+=1
            total+=path.stat().st_size
    return {"files":count,"bytes":total,"truncated":False}

def validate_usage(result):
    if not isinstance(result,dict) or type(result.get("truncated")) is not bool or any(type(result.get(k)) is not int or result[k]<0 for k in ("files","bytes")):raise ValueError("Invalid usage")
    return result

def mean_file_size(result):
    result=validate_usage(result)
    return result["bytes"]/result["files"] if result["files"] else None

def remaining_bytes(result,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid quota")
    result=validate_usage(result)
    return None if result["truncated"] else max(0,maximum-result["bytes"])

def remaining_files(result,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid quota")
    result=validate_usage(result)
    return None if result["truncated"] else max(0,maximum-result["files"])

def quota_status(result,*,max_bytes,max_files):
    return {"remaining_bytes":remaining_bytes(result,max_bytes),"remaining_files":remaining_files(result,max_files),"within_quota":not result["truncated"] and result["bytes"]<=max_bytes and result["files"]<=max_files}

def require_quota(result,**limits):
    if not quota_status(result,**limits)["within_quota"]:raise ValueError("Quota exceeded or scan incomplete")
    return result

def can_accept_file(result,size,*,max_bytes,max_files):
    if type(size) is not int or size<0:raise ValueError("Invalid file size")
    status=quota_status(result,max_bytes=max_bytes,max_files=max_files)
    return status["within_quota"] and status["remaining_bytes"]>=size and status["remaining_files"]>=1

def usage_changes(previous,current):
    a=validate_usage(previous);b=validate_usage(current)
    if a["truncated"] or b["truncated"]:raise ValueError("Incomplete usage scan")
    return {k:b[k]-a[k] for k in ("bytes","files")}

def quota_report(storage,directory=None,*,scan_limit=10000,max_bytes,max_files):
    result=directory_usage(storage,directory,max_files=scan_limit)
    return {"usage":result,"quota":quota_status(result,max_bytes=max_bytes,max_files=max_files)}

def require_directory_capacity(storage,directory=None,*,size,scan_limit=10000,max_bytes,max_files):
    result=directory_usage(storage,directory,max_files=scan_limit)
    if not can_accept_file(result,size,max_bytes=max_bytes,max_files=max_files):raise ValueError("Insufficient directory capacity")
    return result

