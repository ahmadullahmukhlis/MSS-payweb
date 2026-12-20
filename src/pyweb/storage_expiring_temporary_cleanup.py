import os
import stat
import time
from math import isfinite
from pathlib import Path

def cleanup_uploads(storage,*,older_than,limit=100,confirmed=False,clock=time.time):
    if type(older_than) is not int or older_than<1 or type(limit) is not int or not 1<=limit<=1000 or type(confirmed) is not bool or not callable(clock):raise ValueError("Invalid cleanup policy")
    now=clock()
    if type(now) not in (int,float) or not isfinite(now):raise ValueError("Invalid cleanup clock")
    cutoff=now-older_than
    root=storage.root
    selected=[]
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
    if actor is None or not callable(authorize) or authorize(actor,"preview") is not True:raise PermissionError("Cleanup denied")
    return cleanup_preview(storage,**options)

def same_candidate(path,row,cutoff):
    try:
        if path.is_symlink() or not path.is_file():return False
        st=path.stat()
    except FileNotFoundError:return False
    return st.st_mtime<cutoff and (st.st_size,st.st_mtime_ns,st.st_ino,st.st_dev)==(row["bytes"],row["mtime_ns"],row["inode"],row["device"])

def execute_preview(storage,preview,*,actor,authorize,confirmed,lock):
    if confirmed is not True or actor is None or not callable(authorize) or authorize(actor,"delete") is not True:raise PermissionError("Cleanup denied")
    if not isinstance(preview,dict) or set(preview)!={"cutoff","items"} or type(preview["cutoff"]) not in (float,int) or not isfinite(preview["cutoff"]) or preview["cutoff"]>time.time():raise ValueError("Invalid preview")
    rows=preview["items"]
    if not isinstance(rows,list) or len(rows)>1000 or len(set(preview_names(preview)))!=len(rows):raise ValueError("Invalid preview")
    if any(not isinstance(row,dict) or set(row)!={"name","bytes","mtime_ns","inode","device"} or any(type(row[k]) is not int or row[k]<0 for k in ("bytes","inode","device")) or type(row["mtime_ns"]) is not int for row in rows):raise ValueError("Invalid preview entry")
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

