import os
import stat
import time
from math import isfinite
from pathlib import Path

def cleanup_uploads(storage,*,older_than,limit=100,confirmed=False,clock=time.time,scan_limit=None):
    if type(older_than) is not int or older_than<1 or type(limit) is not int or not 1<=limit<=1000 or type(confirmed) is not bool or not callable(clock):raise ValueError("Invalid cleanup policy")
    if scan_limit is not None and (type(scan_limit) is not int or not 1<=scan_limit<=1000000):
        raise ValueError("Invalid scan budget")
    now=clock()
    if type(now) not in (int,float) or not isfinite(now):raise ValueError("Invalid cleanup clock")
    cutoff=now-older_than
    root=Path(storage.root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Invalid storage root")
    selected=[]
    scanned=0
    def eligible(path):
        try:
            relative=path.relative_to(root)
            if not path.name.startswith(".pyweb-upload-") or not relative.parts:return None
            parent=root
            for part in relative.parts[:-1]:
                parent=parent/part
                if parent.is_symlink() or not parent.is_dir():return None
            info=path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_mtime>=cutoff:return None
            return (info.st_dev,info.st_ino,info.st_mtime_ns,info.st_size)
        except (FileNotFoundError,ValueError):return None
    for parent,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=sorted(n for n in dirs if not (Path(parent)/n).is_symlink())
        for name in sorted(files):
            scanned+=1
            if scan_limit is not None and scanned>scan_limit:
                raise ValueError("Cleanup scan budget exceeded")
            path=Path(parent)/name
            identity=eligible(path)
            if identity is not None:selected.append((path,identity))
            if len(selected)>=limit:break
        if len(selected)>=limit:break
    deleted=0
    if confirmed:
        for path,identity in selected:
            if eligible(path)!=identity:continue
            try:path.unlink();deleted+=1
            except FileNotFoundError:continue
    return {"selected":[p.relative_to(root).as_posix() for p,_ in selected],"deleted":deleted}

def validate_cleanup_policy(older_than,limit):
    if type(older_than) is not int or older_than<1 or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid cleanup policy")
    return older_than,limit

def cleanup_cutoff(older_than,*,clock=time.time):
    import math
    validate_cleanup_policy(older_than,1);now=clock()
    if type(now) not in (float,int) or not math.isfinite(now):raise ValueError("Invalid clock")
    return now-older_than

def temporary_name(name):
    if not isinstance(name,str):raise ValueError("Invalid temporary name")
    p=Path(name)
    if p.is_absolute() or ".." in p.parts or "\\" in name or not p.name.startswith(".pyweb-upload-"):raise ValueError("Invalid temporary name")
    return name

def _cleanup_candidate(storage,name):
    root=Path(storage.root)
    path=root/temporary_name(name)
    parent=root
    if parent.is_symlink() or not parent.is_dir():return None
    for part in path.relative_to(root).parts[:-1]:
        parent=parent/part
        if parent.is_symlink() or not parent.is_dir():return None
    return path

def cleanup_preview(storage,*,older_than,limit=100,clock=time.time):
    validate_cleanup_policy(older_than,limit);cutoff=cleanup_cutoff(older_than,clock=clock)
    result=cleanup_uploads(storage,older_than=older_than,limit=limit,clock=lambda:cutoff+older_than)
    rows=[]
    for name in result["selected"]:
        p=_cleanup_candidate(storage,name)
        if p is None:continue
        try:
            if p.is_symlink() or not p.is_file():continue
            st=p.stat()
            if st.st_mtime<cutoff:rows.append({"name":name,"bytes":st.st_size,"mtime_ns":st.st_mtime_ns,"inode":st.st_ino,"device":st.st_dev})
        except FileNotFoundError:continue
    return {"cutoff":cutoff,"items":rows}

def preview_names(preview):
    return tuple(temporary_name(r["name"]) for r in preview["items"])

def preview_bytes(preview):
    return sum(r["bytes"] for r in preview["items"])

def cleanup_report(preview):
    return {"count":len(preview_names(preview)),"bytes":preview_bytes(preview),"cutoff":preview["cutoff"]}

def authorized_preview(storage,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,"preview") is not True:raise PermissionError("Cleanup denied")
    return cleanup_preview(storage,**options)

def same_candidate(path,row,cutoff):
    try:
        if path.is_symlink() or not path.is_file():return False
        st=path.stat()
    except FileNotFoundError:return False
    return st.st_mtime<cutoff and (st.st_size,st.st_mtime_ns,st.st_ino,st.st_dev)==(row["bytes"],row["mtime_ns"],row["inode"],row["device"])

def execute_preview(storage,preview,*,actor,authorize,confirmed,lock):
    from .orm_tools import sync_call
    if confirmed is not True or actor is None or not callable(authorize) or sync_call(authorize,actor,"delete") is not True:raise PermissionError("Cleanup denied")
    if not isinstance(preview,dict) or set(preview)!={"cutoff","items"} or type(preview["cutoff"]) not in (float,int) or not isfinite(preview["cutoff"]) or preview["cutoff"]>time.time():raise ValueError("Invalid preview")
    rows=preview["items"]
    if not isinstance(rows,list) or len(rows)>1000:raise ValueError("Invalid preview")
    if any(not isinstance(row,dict) or set(row)!={"name","bytes","mtime_ns","inode","device"} or any(type(row[k]) is not int or row[k]<0 for k in ("bytes","inode","device")) or type(row["mtime_ns"]) is not int for row in rows):raise ValueError("Invalid preview entry")
    if any(not is_temporary_name(row["name"]) for row in rows) or len(set(preview_names(preview)))!=len(rows):
        raise ValueError("Invalid preview")
    rows=[dict(row) for row in rows]
    deleted=[];skipped=[]
    with lock:
        for row in rows:
            name=temporary_name(row["name"]);p=_cleanup_candidate(storage,name)
            if p is not None and same_candidate(p,row,preview["cutoff"]):
                try:p.unlink();deleted.append(name)
                except FileNotFoundError:skipped.append(name)
            else:skipped.append(name)
    return {"deleted":tuple(deleted),"skipped":tuple(skipped)}

def is_temporary_name(name):
    if not isinstance(name,str) or not name or "\\" in name:return False
    parts=name.split("/")
    return all(p not in ("",".","..") for p in parts) and parts[-1].startswith(".pyweb-upload-") and len(parts[-1])>len(".pyweb-upload-")

def inspect_candidate(storage,name,*,cutoff):
    import stat
    if not is_temporary_name(name):raise ValueError("Invalid temporary name")
    path=_cleanup_candidate(storage,name)
    if path is None:return None
    try:info=path.lstat()
    except FileNotFoundError:return None
    if not stat.S_ISREG(info.st_mode) or info.st_mtime>=cutoff:return None
    return {"name":name,"bytes":info.st_size,"mtime_ns":info.st_mtime_ns,"device":info.st_dev,"inode":info.st_ino}

def cleanup_plan(storage,*,older_than,limit=100,clock=time.time):
    validate_cleanup_policy(older_than,limit)
    now=clock();cutoff=cleanup_cutoff(older_than,clock=lambda:now)
    result=cleanup_uploads(storage,older_than=older_than,limit=limit,clock=lambda:now)
    candidates=[]
    for name in result["selected"]:
        if is_temporary_name(name):
            item=inspect_candidate(storage,name,cutoff=cutoff)
            if item is not None:candidates.append(item)
    return {"cutoff":cutoff,"candidates":tuple(candidates),"possibly_truncated":len(result["selected"])==limit}

def cleanup_summary(plan):
    candidates=plan["candidates"]
    return {"files":len(candidates),"bytes":sum(item["bytes"] for item in candidates),"possibly_truncated":plan["possibly_truncated"]}

def unchanged_candidates(storage,plan):
    if len(plan["candidates"])>1000:raise ValueError("Candidate budget exceeded")
    return tuple(item for item in plan["candidates"] if inspect_candidate(storage,item["name"],cutoff=plan["cutoff"])==item)

def cleanup_changes(previous,current):
    a={x["name"]:x for x in previous["candidates"]};b={x["name"]:x for x in current["candidates"]}
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def select_cleanup_budget(plan,*,max_bytes):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid cleanup budget")
    selected=[];total=0
    for item in plan["candidates"]:
        if type(item["bytes"]) is not int or item["bytes"]<0:raise ValueError("Invalid candidate size")
        if total+item["bytes"]<=max_bytes:selected.append(item);total+=item["bytes"]
    return {**plan,"candidates":tuple(selected)}

def require_complete_preview(plan):
    if plan["possibly_truncated"] is not False:raise RuntimeError("Cleanup preview incomplete")
    return plan

def cleanup_plan_validate(plan):
    if not isinstance(plan,dict) or set(plan)!={'cutoff','candidates','possibly_truncated'} or type(plan['cutoff']) not in (int,float) or not isfinite(plan['cutoff']) or type(plan['possibly_truncated']) is not bool or not isinstance(plan['candidates'],(tuple,list)) or len(plan['candidates'])>1000:raise ValueError('Invalid cleanup plan')
    rows=[];seen=set()
    for v in plan['candidates']:
        if not isinstance(v,dict) or set(v)!={'name','bytes','mtime_ns','device','inode'} or not is_temporary_name(v['name']) or v['name'] in seen or any(type(v[k]) is not int or v[k]<0 for k in ('bytes','device','inode')) or type(v['mtime_ns']) is not int:raise ValueError('Invalid cleanup candidate')
        seen.add(v['name']);rows.append(dict(v))
    return {**plan,'candidates':tuple(rows)}

def cleanup_plan_digest(plan):
    import hashlib,json
    return hashlib.sha256(json.dumps(cleanup_plan_validate(plan),sort_keys=True).encode()).hexdigest()

def cleanup_plan_verify(plan,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(cleanup_plan_digest(plan),digest):raise ValueError('Plan mismatch')
    return cleanup_plan_validate(plan)

def cleanup_plan_select(plan,names):
    rows=cleanup_plan_validate(plan);index={v['name']:v for v in rows['candidates']}
    if not isinstance(names,(tuple,list)) or len(names)>1000 or len(set(names))!=len(names) or not set(names)<=index.keys():raise ValueError('Unknown selection')
    return {**rows,'candidates':tuple(index[k] for k in names)}

def cleanup_plan_budget(plan,*,max_bytes,max_files):
    rows=cleanup_plan_validate(plan)
    if type(max_bytes) is not int or max_bytes<0 or type(max_files) is not int or not 0<=max_files<=1000:raise ValueError('Invalid cleanup budget')
    if len(rows['candidates'])>max_files or sum(v['bytes'] for v in rows['candidates'])>max_bytes:raise ValueError('Cleanup budget exceeded')
    return rows

def cleanup_plan_preview_document(plan):
    rows=cleanup_plan_validate(plan)
    return {'cutoff':rows['cutoff'],'items':list(rows['candidates'])}

def cleanup_plan_execute(storage,plan,digest,*,actor,authorize,confirmed,lock,max_bytes,max_files):
    rows=cleanup_plan_budget(cleanup_plan_verify(plan,digest),max_bytes=max_bytes,max_files=max_files)
    return execute_preview(storage,cleanup_plan_preview_document(rows),actor=actor,authorize=authorize,confirmed=confirmed,lock=lock)

def cleanup_plan_result(plan,result):
    rows=cleanup_plan_validate(plan);index={v['name']:v['bytes'] for v in rows['candidates']}
    if not isinstance(result,dict) or set(result)!={'deleted','skipped'} or any(not isinstance(v,(tuple,list)) for v in result.values()):raise ValueError('Invalid cleanup result')
    names=(*result['deleted'],*result['skipped'])
    if len(names)!=len(set(names)) or set(names)!=index.keys():raise ValueError('Cleanup inventory mismatch')
    return {'deleted_bytes':sum(index[k] for k in result['deleted']),'deleted':len(result['deleted']),'skipped':len(result['skipped'])}

def cleanup_plan_require_success(plan,result):
    report=cleanup_plan_result(plan,result)
    if report['skipped']:raise RuntimeError('Cleanup incomplete')
    return report

def cleanup_plan_retry(plan,result):
    cleanup_plan_result(plan,result)
    return cleanup_plan_select(plan,result['skipped'])
