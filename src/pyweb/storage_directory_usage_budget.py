import os
from pathlib import Path

def directory_usage(storage,directory=None,*,max_files=10000,max_bytes=None):
    if type(max_files) is not int or not 1<=max_files<=100000 or (max_bytes is not None and (type(max_bytes) is not int or max_bytes<0)):raise ValueError("Invalid usage budget")
    root=storage.root if directory is None else storage.path(directory)
    if not root.is_dir():raise NotADirectoryError(root)
    count=total=0
    for parent,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=sorted(name for name in dirs if not name.startswith(".pyweb-upload-") and not (Path(parent)/name).is_symlink())
        for name in sorted(files):
            path=Path(parent)/name
            if name.startswith(".pyweb-upload-") or path.is_symlink() or not path.is_file():continue
            try:size=path.stat().st_size
            except FileNotFoundError:continue
            if count>=max_files or (max_bytes is not None and total+size>max_bytes):return {"files":count,"bytes":total,"truncated":True}
            count+=1;total+=size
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


def quota_projection(result,*,added_bytes,added_files=1):
    row=validate_usage(result)
    if row['truncated'] or any(type(v) is not int or v<0 for v in (added_bytes,added_files)):raise ValueError('Invalid quota projection')
    return {'files':row['files']+added_files,'bytes':row['bytes']+added_bytes,'truncated':False}


def quota_batch_projection(result,sizes):
    from itertools import islice
    rows=tuple(islice(sizes,1001))
    if len(rows)>1000 or any(type(v) is not int or v<0 for v in rows):raise ValueError('Invalid batch')
    return quota_projection(result,added_bytes=sum(rows),added_files=len(rows))


def quota_batch_admission(result,sizes,*,max_bytes,max_files):
    return quota_status(quota_batch_projection(result,sizes),max_bytes=max_bytes,max_files=max_files)


def quota_replacement(result,old_size,new_size):
    row=validate_usage(result)
    if row['truncated'] or any(type(v) is not int or v<0 for v in (old_size,new_size)) or row['files']<1 or old_size>row['bytes']:raise ValueError('Invalid replacement')
    return {**row,'bytes':row['bytes']-old_size+new_size}


def quota_release(result,size):
    row=validate_usage(result)
    if row['truncated'] or type(size) is not int or not 0<=size<=row['bytes'] or row['files']<1:raise ValueError('Invalid release')
    return {**row,'files':row['files']-1,'bytes':row['bytes']-size}


def quota_utilization(result,*,max_bytes,max_files):
    status=quota_status(result,max_bytes=max_bytes,max_files=max_files)
    return {'bytes':None if result['truncated'] or not max_bytes else result['bytes']/max_bytes,'files':None if result['truncated'] or not max_files else result['files']/max_files,**status}


def quota_require_batch(result,sizes,*,max_bytes,max_files):
    projected=quota_batch_projection(result,sizes)
    return require_quota(projected,max_bytes=max_bytes,max_files=max_files)


def quota_fleet_report(results,limits):
    if not isinstance(results,dict) or not isinstance(limits,dict) or results.keys()!=limits.keys() or len(results)>100:raise ValueError('Invalid quota inventory')
    return {k:quota_utilization(v,**limits[k]) for k,v in results.items()}


def quota_write_new(storage,name,data,*,lock,max_bytes,max_files):
    if not isinstance(data,bytes):raise TypeError('Expected bytes')
    with lock:
        usage=directory_usage(storage,max_files=max(1,min(max_files,100000)))
        require_quota(quota_projection(usage,added_bytes=len(data)),max_bytes=max_bytes,max_files=max_files)
        return storage.put_stream(name,[data],max_bytes=len(data),overwrite=False)


def quota_admission_rule(*,max_bytes,max_files):
    quota_status({'files':0,'bytes':0,'truncated':False},max_bytes=max_bytes,max_files=max_files)
    return lambda result,size:can_accept_file(result,size,max_bytes=max_bytes,max_files=max_files)

def quota_operation(result,operation):
    if not isinstance(operation,dict): raise ValueError('Invalid operation')
    kind=operation.get('kind')
    if kind=='add' and set(operation)=={'kind','size'}: return quota_projection(result,added_bytes=operation['size'])
    if kind=='delete' and set(operation)=={'kind','size'}: return quota_release(result,operation['size'])
    if kind=='replace' and set(operation)=={'kind','old_size','new_size'}: return quota_replacement(result,operation['old_size'],operation['new_size'])
    raise ValueError('Invalid operation')

def quota_operation_plan(result,operations,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid budget')
    ops=tuple(islice(operations,maximum+1))
    if len(ops)>maximum: raise ValueError('Too many operations')
    current=dict(validate_usage(result))
    if current['truncated']: raise ValueError('Incomplete scan')
    rows=[]
    for op in ops:
        current=quota_operation(current,op);rows.append(current)
    return tuple(rows)

def quota_operation_peaks(result,operations,**limits):
    rows=(validate_usage(result),*quota_operation_plan(result,operations,**limits))
    return {'bytes':max(v['bytes'] for v in rows),'files':max(v['files'] for v in rows)}

def quota_require_operations(result,operations,*,max_bytes,max_files):
    rows=quota_operation_plan(result,operations)
    for row in (result,*rows): require_quota(row,max_bytes=max_bytes,max_files=max_files)
    return rows[-1] if rows else dict(result)

def quota_operation_report(result,operations,*,max_bytes,max_files):
    rows=quota_operation_plan(result,operations);final=rows[-1] if rows else result
    return {'initial':quota_status(result,max_bytes=max_bytes,max_files=max_files),'final':quota_status(final,max_bytes=max_bytes,max_files=max_files),'steps':tuple(quota_status(v,max_bytes=max_bytes,max_files=max_files) for v in rows)}

def quota_available_batch_prefix(result,sizes,*,max_bytes,max_files):
    from itertools import islice
    sizes=tuple(islice(sizes,1001))
    if len(sizes)>1000 or any(type(v) is not int or v<0 for v in sizes): raise ValueError('Invalid sizes')
    current=validate_usage(result);count=0
    for size in sizes:
        if not can_accept_file(current,size,max_bytes=max_bytes,max_files=max_files): break
        current=quota_projection(current,added_bytes=size);count+=1
    return count

def quota_replacement_admission(result,old_size,new_size,*,max_bytes,max_files):
    return quota_status(quota_replacement(result,old_size,new_size),max_bytes=max_bytes,max_files=max_files)

def quota_overage(result,*,max_bytes,max_files):
    status=quota_status(result,max_bytes=max_bytes,max_files=max_files)
    return None if result['truncated'] else {'bytes':max(0,result['bytes']-max_bytes),'files':max(0,result['files']-max_files)}

def quota_require_fleet(results,limits):
    rows=quota_fleet_report(results,limits)
    if any(not row['within_quota'] for row in rows.values()): raise ValueError('Fleet quota exceeded')
    return rows

def quota_capacity_for(result,size,*,max_bytes,max_files):
    if type(size) is not int or size<=0: raise ValueError('Invalid size')
    status=quota_status(result,max_bytes=max_bytes,max_files=max_files)
    if not status['within_quota']: return 0
    return min(status['remaining_files'],status['remaining_bytes']//size)
