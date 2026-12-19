import time
from pathlib import Path

def cleanup_uploads(storage,*,older_than,limit=100,confirmed=False,clock=time.time):
    if type(older_than) is not int or older_than<1 or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid cleanup policy")
    cutoff=clock()-older_than
    selected=[]
    for path in storage.root.rglob(".pyweb-upload-*"):
        if len(selected)>=limit:break
        if path.is_symlink() or not path.is_file():continue
        relative=path.relative_to(storage.root).as_posix()
        try:
            checked=storage.path(relative)
            if checked.stat().st_mtime<cutoff:selected.append(relative)
        except (ValueError,FileNotFoundError):continue
    deleted=0
    if confirmed is True:
        for name in selected:
            try:
                path=storage.path(name)
                if path.stat().st_mtime<cutoff:
                    path.unlink()
                    deleted+=1
            except FileNotFoundError:continue
    return {"selected":selected,"deleted":deleted}

def validate_cleanup_policy(older_than,limit):
    if type(older_than) is not int or older_than<1 or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid cleanup policy")
    return older_than,limit

def cleanup_cutoff(older_than,*,clock=time.time):
    import math
    validate_cleanup_policy(older_than,1);now=clock()
    if type(now) not in (float,int) or not math.isfinite(now):raise ValueError("Invalid clock")
    return now-older_than

def temporary_name(name):
    p=Path(name)
    if not isinstance(name,str) or p.is_absolute() or ".." in p.parts or "\\" in name or not p.name.startswith(".pyweb-upload-"):raise ValueError("Invalid temporary name")
    return name

def cleanup_preview(storage,*,older_than,limit=100,clock=time.time):
    validate_cleanup_policy(older_than,limit);cutoff=cleanup_cutoff(older_than,clock=clock)
    result=cleanup_uploads(storage,older_than=older_than,limit=limit,clock=lambda:cutoff+older_than)
    rows=[]
    for name in result["selected"]:
        p=storage.path(temporary_name(name))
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
    rows=preview["items"]
    if not isinstance(rows,list) or len(rows)>1000 or len(set(preview_names(preview)))!=len(rows):raise ValueError("Invalid preview")
    deleted=[];skipped=[]
    with lock:
        for row in rows:
            name=temporary_name(row["name"]);p=storage.path(name)
            if same_candidate(p,row,preview["cutoff"]):
                p.unlink();deleted.append(name)
            else:skipped.append(name)
    return {"deleted":tuple(deleted),"skipped":tuple(skipped)}
