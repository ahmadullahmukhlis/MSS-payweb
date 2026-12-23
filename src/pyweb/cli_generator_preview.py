"""Read-only preview for every built-in code generator."""
from pathlib import Path
from collections.abc import Mapping
from hashlib import sha256
import json
from .cli_generators import identifier,controller_plan,model_plan

def preview_root(root):
    root=Path(root).resolve(strict=True)
    if not root.is_dir() or not (root/"main.py").is_file():raise ValueError("Run inside a PyWeb project")
    return root

def preview_path(name):
    if not isinstance(name,str) or not 1<=len(name)<=1024 or "\\" in name or any(ord(c)<32 or ord(c)==127 for c in name):raise ValueError("Invalid generated path")
    p=Path(name)
    if p.is_absolute() or not p.parts or any(part in ("",".","..") for part in name.split("/")):raise ValueError("Invalid generated path")
    return p

def preview_source(source,path,*,maximum=1048576):
    if type(maximum) is not int or not 1<=maximum<=10485760 or not isinstance(source,str):raise ValueError("Invalid source budget")
    raw=source.encode("utf-8")
    if len(raw)>maximum:raise ValueError("Generated source exceeds budget")
    if path.suffix==".py":compile(source,str(path),"exec")
    return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}

def preview_destination(root,path):
    root=preview_root(root);path=preview_path(str(path));target=root/path
    if not target.resolve().is_relative_to(root):return "outside-root"
    if any(p.is_symlink() for p in (target,*target.parents) if p!=root and p.is_relative_to(root)):return "symlink"
    if target.exists():return "exists"
    if any(p.exists() and not p.is_dir() for p in target.parents if p!=root and p.is_relative_to(root)):return "parent-not-directory"
    return "ready"

def preview_plan(plan,*,root,show_source=False,maximum=1000,max_bytes=10485760):
    root=preview_root(root)
    if not isinstance(plan,Mapping) or type(maximum) is not int or not 1<=maximum<=1000 or not 1<=len(plan)<=maximum or type(max_bytes) is not int or not 1<=max_bytes<=10485760 or type(show_source) is not bool:raise ValueError("Invalid generation plan")
    result=[];total=0
    for name,source in sorted(plan.items()):
        path=preview_path(name)
        row={"path":path.as_posix(),**preview_source(source,path,maximum=max_bytes),"status":preview_destination(root,path)}
        total+=row["bytes"]
        if total>max_bytes:raise ValueError("Generated plan exceeds byte budget")
        if show_source:row["source"]=source
        result.append(row)
    names={r["path"] for r in result}
    for row in result:
        if any(p.as_posix() in names for p in Path(row["path"]).parents if p!=Path(".")):row["status"]="planned-parent-conflict"
    return {"ready":all(r["status"]=="ready" for r in result),"count":len(result),"bytes":total,"files":result}

def generator_preview(kind,args,*,root,show_source=False):
    from .cli import generator_source_plan
    name=identifier(args.name)
    plan=controller_plan(name,args) if kind=="controller" else model_plan(name,args) if kind=="model" else None
    return preview_plan(generator_source_plan(kind,name) if plan is None else plan,root=root,show_source=show_source)

def preview_conflicts(report):
    return tuple(r["path"] for r in report["files"] if r["status"]!="ready")

def preview_digest(report):
    rows=[{"path":r["path"],"bytes":r["bytes"],"sha256":r["sha256"]} for r in report["files"]]
    return sha256(json.dumps(rows,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def preview_json(report):
    return json.dumps(report,ensure_ascii=False,separators=(",",":"),allow_nan=False)

def show_generator_preview(report,*,as_json=False,stream=None):
    import sys
    from .cli_tables import clean_cell
    stream=sys.stdout if stream is None else stream
    if as_json:print(preview_json(report),file=stream);return
    print("Code generation preview (no files written)",file=stream)
    for row in report["files"]:
        print(f"  {row['status'].upper():<25} {clean_cell(row['path'])} ({row['bytes']} bytes)",file=stream)
        if "source" in row:
            for line in row["source"].splitlines():print("    "+clean_cell(line),file=stream)
    print(f"{report['count']} file(s), {report['bytes']} bytes. "+("Ready." if report["ready"] else "Resolve conflicts before generation."),file=stream)
