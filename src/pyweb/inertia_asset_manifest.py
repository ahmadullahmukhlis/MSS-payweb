import hashlib
import json
from pathlib import Path
from .inertia import Inertia

def from_manifest(path,entry,*,asset_prefix="/assets/",**kwargs):
    if not asset_prefix.startswith("/") or asset_prefix.startswith("//") or not asset_prefix.endswith("/") or "\\" in asset_prefix or any(p in (".","..") for p in asset_prefix.split("/")):
        raise ValueError("Invalid asset prefix")
    with Path(path).open("rb") as file:
        raw=file.read(1048577)
    if len(raw)>1048576: raise ValueError("Manifest too large")
    manifest=json.loads(raw)
    asset=manifest[entry]["file"]
    if not isinstance(asset,str) or not asset or any(p in ("",".","..") for p in asset.split("/")) or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/._-" for c in asset):
        raise ValueError("Invalid manifest asset")
    return Inertia(asset_url=asset_prefix+asset,version=hashlib.sha256(raw).hexdigest(),**kwargs)

def validate_asset(name):
    import re
    if not isinstance(name,str) or not 1<=len(name)<=1024 or not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*",name) or any(p in (".","..") for p in name.split("/")):raise ValueError("Invalid asset")
    return name

def validate_graph(manifest):
    if not isinstance(manifest,dict) or not 1<=len(manifest)<=10000:raise ValueError("Invalid manifest")
    graph={}
    for key,row in manifest.items():
        if not isinstance(key,str) or not 1<=len(key)<=1024 or not isinstance(row,dict):raise ValueError("Invalid manifest record")
        result={"file":validate_asset(row.get("file"))}
        for field in ("imports","dynamicImports","css","assets"):
            values=row.get(field,[])
            if not isinstance(values,list) or len(values)>1000 or any(not isinstance(v,str) or not v for v in values) or len(set(values))!=len(values):raise ValueError("Invalid dependency list")
            result[field]=tuple(values if field in ("imports","dynamicImports") else map(validate_asset,values))
        graph[key]=result
    if any(dep not in graph for row in graph.values() for dep in (*row["imports"],*row["dynamicImports"])):raise ValueError("Unknown manifest dependency")
    return graph

def read_graph(path,*,max_bytes=1048576):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216:raise ValueError("Invalid manifest budget")
    with Path(path).open("rb") as stream:raw=stream.read(max_bytes+1)
    if len(raw)>max_bytes:raise ValueError("Manifest exceeds budget")
    def pairs(rows):
        result={}
        for k,v in rows:
            if k in result:raise ValueError("Duplicate manifest key")
            result[k]=v
        return result
    def reject(value):raise ValueError("Nonfinite manifest value")
    return validate_graph(json.loads(raw,object_pairs_hook=pairs,parse_constant=reject)),hashlib.sha256(raw).hexdigest()

def dependency_order(manifest,entry,*,dynamic=False,max_entries=1000):
    if type(dynamic) is not bool or type(max_entries) is not int or not 1<=max_entries<=10000:raise ValueError("Invalid traversal budget")
    graph=validate_graph(manifest)
    if entry not in graph:raise ValueError("Unknown entry")
    seen=set();active=set();order=[];stack=[(entry,False)]
    while stack:
        key,exit=stack.pop()
        if exit:
            active.remove(key);seen.add(key);order.append(key);continue
        if key in seen or key in active:continue
        if len(seen)+len(active)>=max_entries:raise ValueError("Dependency budget exceeded")
        active.add(key);stack.append((key,True))
        row=graph[key];deps=row["imports"]+(row["dynamicImports"] if dynamic else ())
        stack.extend((dep,False) for dep in reversed(deps))
    return tuple(order)

def entry_inventory(manifest,entry,**options):
    order=dependency_order(manifest,entry,**options);graph=validate_graph(manifest)
    return {"entry":graph[entry]["file"],"modules":tuple(dict.fromkeys(graph[k]["file"] for k in order)),"styles":tuple(dict.fromkeys(a for k in order for a in graph[k]["css"])),"assets":tuple(dict.fromkeys(a for k in order for a in graph[k]["assets"]))}

def validate_prefix(prefix):
    import re
    if not isinstance(prefix,str) or not re.fullmatch(r"/(?:[A-Za-z0-9_-]+/)+",prefix):raise ValueError("Invalid prefix")
    return prefix

def entry_urls(manifest,entry,*,prefix="/assets/",**options):
    prefix=validate_prefix(prefix);rows=entry_inventory(manifest,entry,**options)
    return {"entry":prefix+rows["entry"],**{k:tuple(prefix+p for p in rows[k]) for k in ("modules","styles","assets")}}

def require_asset_files(root,manifest,entry,**options):
    root=Path(root).resolve(strict=True);rows=entry_inventory(manifest,entry,**options)
    for name in set((*rows["modules"],*rows["styles"],*rows["assets"])):
        p=(root/name).resolve(strict=True)
        if not p.is_relative_to(root) or not p.is_file():raise ValueError("Invalid release file")
    return rows

def graph_changes(previous,current,entry,**options):
    a,b=(entry_inventory(rows,entry,**options) for rows in (previous,current))
    x=set((*a["modules"],*a["styles"],*a["assets"]));y=set((*b["modules"],*b["styles"],*b["assets"]))
    return {"added":tuple(sorted(y-x)),"removed":tuple(sorted(x-y)),"entry_changed":a["entry"]!=b["entry"]}

def verified_inertia(path,entry,root,*,asset_prefix="/assets/",**kwargs):
    graph,version=read_graph(path)
    # Convert normalized tuples to the original Vite list representation.
    raw={k:{name:list(v) if isinstance(v,tuple) else v for name,v in row.items()} for k,row in graph.items()}
    require_asset_files(root,raw,entry)
    urls=entry_urls(raw,entry,prefix=asset_prefix)
    return Inertia(asset_url=urls["entry"],version=version,**kwargs)


def entry_release_snapshot(manifest,entry,root,*,maximum=104857600,dynamic=False,max_entries=1000):
    """Hash the actual entry assets, including CSS and static resources.

    The release directory must be controlled by the deployment process.
    No file is modified. The digest is a content identifier, not a signature.
    """
    import os,stat
    if type(maximum) is not int or not 1<=maximum<=1073741824:
        raise ValueError("Invalid release budget")
    root=Path(root).resolve(strict=True)
    if not root.is_dir():raise ValueError("Expected asset directory")
    inventory=entry_inventory(manifest,entry,dynamic=dynamic,max_entries=max_entries)
    names=tuple(sorted(set((*inventory["modules"],*inventory["styles"],*inventory["assets"]))))
    records={}
    total=0
    for name in names:
        path=(root/name).resolve(strict=True)
        if not path.is_relative_to(root):raise ValueError("Asset escapes release root")
        if not path.is_file():raise ValueError("Invalid release file")
        with path.open("rb") as stream:
            before=os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_size>maximum-total:
                raise ValueError("Invalid file or release budget exceeded")
            digest=hashlib.sha256()
            count=0
            while chunk:=stream.read(min(65536,maximum-total-count+1)):
                count+=len(chunk)
                if total+count>maximum:raise ValueError("Release budget exceeded")
                digest.update(chunk)
            after=os.fstat(stream.fileno())
            if count!=before.st_size or (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
                raise ValueError("Release file changed during read")
        total+=count
        records[name]={"bytes":count,"sha256":digest.hexdigest()}
    descriptor={"inventory":inventory,"files":records,"total_bytes":total}
    version=hashlib.sha256(json.dumps(descriptor,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return {**descriptor,"version":version}

def content_verified_inertia(path,entry,root,*,expected=None,asset_prefix="/assets/",maximum=104857600,**kwargs):
    import hmac,re
    if expected is not None and (not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected)):
        raise ValueError("Invalid expected release version")
    prefix=validate_prefix(asset_prefix)
    graph,_=read_graph(path)
    raw={k:{name:list(v) if isinstance(v,tuple) else v for name,v in row.items()} for k,row in graph.items()}
    report=entry_release_snapshot(raw,entry,root,maximum=maximum)
    if expected is not None and not hmac.compare_digest(expected,report["version"]):
        raise ValueError("Release content changed")
    return Inertia(asset_url=prefix+report["inventory"]["entry"],version=report["version"],**kwargs)
