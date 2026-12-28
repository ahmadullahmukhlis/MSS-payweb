from itertools import islice
from collections.abc import Mapping

def _entry_selection(entries,maximum=10000):
    if isinstance(entries,(str,bytes,Mapping)):raise ValueError("Invalid entry inventory")
    try:rows=tuple(islice(iter(entries),maximum+1))
    except TypeError:raise ValueError("Invalid entry inventory") from None
    if len(rows)>maximum or any(not isinstance(n,str) or not 1<=len(n)<=4096 or not n.isprintable() or not n.strip() for n in rows):
        raise ValueError("Invalid entry inventory")
    return tuple(dict.fromkeys(rows))

def validate_manifest(manifest,entries,*,maximum=10000,max_edges=100000):
    if not isinstance(manifest,dict):raise TypeError("Manifest required")
    if type(maximum) is not int or not 1<=maximum<=100000 or type(max_edges) is not int or not 1<=max_edges<=1000000 or isinstance(entries,(str,bytes)):
        raise ValueError("Invalid manifest budget")
    def name_ok(name):
        return isinstance(name,str) and 1<=len(name)<=4096 and name.isprintable() and bool(name.strip())
    def asset(path):
        if not name_ok(path) or any(c in path for c in "\\?#:") or path.startswith("/") or any(part in ("", ".", "..") for part in path.split("/")):raise ValueError("Invalid asset path")
        return path
    pending=list(_entry_selection(entries,maximum))
    visited=set()
    edges=0
    while pending:
        name=pending.pop()
        if name in visited:continue
        row=manifest.get(name)
        if not isinstance(row,dict):raise ValueError("Missing manifest entry: "+name)
        visited.add(name)
        if len(visited)>maximum:raise ValueError("Manifest entry budget exceeded")
        asset(row.get("file"))
        for field in ("css","assets","imports","dynamicImports"):
            values=row.get(field,[])
            if not isinstance(values,(list,tuple)):raise ValueError("Invalid manifest dependency inventory")
            edges+=len(values)
            if edges>max_edges:raise ValueError("Manifest dependency budget exceeded")
            for value in values:
                if field in ("css","assets"):asset(value)
                elif not name_ok(value):raise ValueError("Invalid dependency name")
                else:pending.append(value)
    return sorted(visited)

def entry_names(manifest):
    if not isinstance(manifest,dict) or len(manifest)>100000:raise ValueError("Invalid manifest")
    return tuple(sorted(_entry_selection(manifest.keys(),100000)))

def dependency_names(manifest,entry):
    return tuple(name for name in validate_manifest(manifest,[entry]) if name!=entry)

def static_dependencies(manifest,entry):
    validate_manifest(manifest,[entry])
    visited=set();pending=[entry]
    while pending:
        name=pending.pop()
        if name in visited:continue
        visited.add(name);pending.extend(manifest[name].get("imports",[]))
    return tuple(sorted(visited-{entry}))

def entry_file(manifest,entry):
    validate_manifest(manifest,[entry])
    return manifest[entry]["file"]

def asset_inventory(manifest,entries):
    result=set()
    for name in validate_manifest(manifest,entries):
        row=manifest[name]
        result.add(row["file"])
        result.update(row.get("css",[]));result.update(row.get("assets",[]))
    return tuple(sorted(result))

def stylesheet_files(manifest,entry,*,include_dynamic=False):
    names=validate_manifest(manifest,[entry]) if include_dynamic else (entry,*static_dependencies(manifest,entry))
    return tuple(sorted({path for n in names for path in manifest[n].get("css",[])}))

def preload_files(manifest,entry):
    return tuple(dict.fromkeys(manifest[name]["file"] for name in static_dependencies(manifest,entry)))

def dynamic_files(manifest,entry):
    dynamic=set(dependency_names(manifest,entry))-set(static_dependencies(manifest,entry))
    return tuple(sorted({manifest[name]["file"] for name in dynamic}))

def asset_report(manifest,entry):
    return {"entry":entry_file(manifest,entry),"preload":preload_files(manifest,entry),"stylesheets":stylesheet_files(manifest,entry),"dynamic":dynamic_files(manifest,entry)}

def unreachable_entries(manifest,entries):
    return tuple(sorted(set(entry_names(manifest))-set(validate_manifest(manifest,entries))))

def asset_size_inventory(manifest,entries,size_for):
    from .orm_tools import sync_call
    if not callable(size_for):raise TypeError("Expected size provider")
    sizes={}
    for path in asset_inventory(manifest,entries):
        size=sync_call(size_for,path)
        if type(size) is not int or size<0:raise ValueError("Invalid asset size")
        sizes[path]=size
    return sizes

def asset_initial_inventory(manifest,entry):
    names=(entry,*static_dependencies(manifest,entry));result=set()
    for name in names:
        row=manifest[name]
        result.add(row["file"]);result.update(row.get("css",[]));result.update(row.get("assets",[]))
    return tuple(sorted(result))

def asset_lazy_inventory(manifest,entry):
    return tuple(sorted(set(asset_inventory(manifest,[entry]))-set(asset_initial_inventory(manifest,entry))))

def asset_delivery_report(manifest,entry,size_for):
    from .orm_tools import sync_call
    if not callable(size_for):raise TypeError("Expected size provider")
    files=asset_inventory(manifest,[entry])
    initial=asset_initial_inventory(manifest,entry)
    lazy=tuple(sorted(set(files)-set(initial)))
    sizes={}
    for path in files:
        size=sync_call(size_for,path)
        if type(size) is not int or size<0:raise ValueError("Invalid asset size")
        sizes[path]=size
    return {"initial":initial,"lazy":lazy,"initial_bytes":sum(sizes[p] for p in initial),"lazy_bytes":sum(sizes[p] for p in lazy),"total_bytes":sum(sizes.values())}

def asset_require_budget(manifest,entry,size_for,*,initial_max,total_max):
    if any(type(v) is not int or v<0 for v in (initial_max,total_max)):raise ValueError("Invalid budget")
    result=asset_delivery_report(manifest,entry,size_for)
    if result["initial_bytes"]>initial_max or result["total_bytes"]>total_max:raise ValueError("Asset budget exceeded")
    return result

def asset_delivery_digest(manifest,entries):
    import json,hashlib
    names=validate_manifest(manifest,entries)
    rows={name:manifest[name] for name in names}
    return hashlib.sha256(json.dumps(rows,sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()

def asset_delivery_changes(previous,current,entries):
    entries=_entry_selection(entries)
    a=set(asset_inventory(previous,entries));b=set(asset_inventory(current,entries))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def asset_shared_files(manifest,entries):
    from collections import Counter
    entries=_entry_selection(entries)
    validate_manifest(manifest,entries)
    counts=Counter(p for e in entries for p in asset_initial_inventory(manifest,e))
    return tuple(sorted(p for p,n in counts.items() if n>1))

def asset_entry_budgets(manifest,entries,size_for):
    return {name:asset_delivery_report(manifest,name,size_for) for name in validate_manifest(manifest,entries)}

def asset_preload_budget(manifest,entry,size_for,*,maximum):
    from .orm_tools import sync_call
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid preload budget")
    if not callable(size_for):raise TypeError("Expected size provider")
    selected=[];total=0
    main=entry_file(manifest,entry)
    for path in preload_files(manifest,entry):
        if path==main:continue
        size=sync_call(size_for,path)
        if type(size) is not int or size<0:raise ValueError("Invalid size")
        if total+size<=maximum:selected.append(path);total+=size
    return {"files":tuple(selected),"bytes":total}

def asset_release_compatibility(previous,current,entries):
    """Identify entry points removed from the new manifest and changed output files."""
    entries=_entry_selection(entries)
    validate_manifest(previous,entries)
    if not isinstance(current,dict):raise TypeError("Manifest required")
    removed=tuple(k for k in entries if k not in current)
    retained=tuple(k for k in entries if k in current)
    validate_manifest(current,retained)
    changed={k:{"previous":previous[k]["file"],"current":current[k]["file"]} for k in retained if previous[k]["file"]!=current[k]["file"]}
    return {"removed":removed,"changed":changed}
