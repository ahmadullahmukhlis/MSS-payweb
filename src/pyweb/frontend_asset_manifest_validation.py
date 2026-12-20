from pathlib import PurePosixPath
from itertools import islice

def validate_manifest(manifest,entries,*,maximum=10000,max_edges=100000):
    if not isinstance(manifest,dict):raise TypeError("Manifest required")
    if type(maximum) is not int or not 1<=maximum<=100000 or type(max_edges) is not int or not 1<=max_edges<=1000000 or isinstance(entries,(str,bytes)):
        raise ValueError("Invalid manifest budget")
    def name_ok(name):
        return isinstance(name,str) and 1<=len(name)<=4096 and name.isprintable() and bool(name.strip())
    def asset(path):
        if not name_ok(path) or any(c in path for c in "\\?#:") or path.startswith("/") or ".." in PurePosixPath(path).parts:raise ValueError("Invalid asset path")
        return path
    pending=list(islice(entries,maximum+1))
    if len(pending)>maximum or any(not name_ok(n) for n in pending):raise ValueError("Invalid entry inventory")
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
    if not isinstance(manifest,dict) or any(not isinstance(k,str) for k in manifest):raise ValueError("Invalid manifest")
    return tuple(sorted(manifest))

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
