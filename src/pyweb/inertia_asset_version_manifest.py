import hashlib,json
from .inertia import Inertia,local_url
def versioned_inertia(manifest,entry,**options):
    if not isinstance(manifest,dict) or entry not in manifest:raise ValueError("Missing asset entry")
    record=manifest[entry]
    if not isinstance(record,dict) or not isinstance(record.get("file"),str):raise ValueError("Invalid asset record")
    file=record["file"]
    if file.startswith("/") or any(p in ("",".","..") for p in file.split("/")):raise ValueError("Invalid asset path")
    asset=local_url("/"+file)
    version=hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    return Inertia(asset_url=asset,version=version,**options)

def validate_manifest(manifest):
    if not isinstance(manifest,dict) or not 1<=len(manifest)<=1000:
        raise ValueError("Invalid asset manifest")
    for name,record in manifest.items():
        if not isinstance(name,str) or not name or not isinstance(record,dict):
            raise ValueError("Invalid asset entry")
        asset_path(record.get("file"))
        css=record.get("css",[])
        if not isinstance(css,list) or len(css)>100:
            raise ValueError("Invalid stylesheet list")
        for path in css:
            asset_path(path)
    return manifest

def asset_path(file):
    if not isinstance(file,str) or not file or len(file)>1024 or any(c in file for c in ("\\","?","#","%")) or any(ord(c)<32 or ord(c)==127 for c in file) or any(p in ("",".","..") for p in file.split("/")):
        raise ValueError("Invalid asset path")
    return local_url("/"+file)

def asset_version(manifest):
    validate_manifest(manifest)
    return hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def entry_names(manifest):
    return tuple(sorted(validate_manifest(manifest)))

def entry_assets(manifest,entry):
    record=validate_manifest(manifest)[entry]
    return tuple(dict.fromkeys(asset_path(p) for p in [record["file"],*record.get("css",[])]))

def asset_inventory(manifest):
    return tuple(sorted({p for n in entry_names(manifest) for p in entry_assets(manifest,n)}))

def release_changes(previous,current):
    a,b=validate_manifest(previous),validate_manifest(current)
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def release_report(manifest):
    return {"version":asset_version(manifest),"entries":entry_names(manifest),"assets":asset_inventory(manifest)}

def require_version(manifest,expected):
    version=asset_version(manifest)
    if expected!=version:
        raise ValueError("Asset version mismatch")
    return version

def checked_inertia(manifest,entry,*,expected=None,**options):
    validate_manifest(manifest)
    if expected is not None:
        require_version(manifest,expected)
    return versioned_inertia(manifest,entry,**options)


def read_version_manifest(path,*,maximum=1048576):
    from pathlib import Path
    if type(maximum) is not int or not 1<=maximum<=16777216: raise ValueError('Invalid manifest limit')
    with Path(path).open('rb') as stream: raw=stream.read(maximum+1)
    if len(raw)>maximum: raise ValueError('Manifest exceeds budget')
    def pairs(items):
        result={}
        for k,v in items:
            if k in result: raise ValueError('Duplicate manifest key')
            result[k]=v
        return result
    def reject(value): raise ValueError('Invalid JSON number')
    return validate_manifest(json.loads(raw,object_pairs_hook=pairs,parse_constant=reject))


def manifest_entry(manifest,entry):
    from copy import deepcopy
    return deepcopy(validate_manifest(manifest)[entry])


def asset_files(manifest,root):
    from pathlib import Path
    base=Path(root).resolve(strict=True)
    if not base.is_dir(): raise ValueError('Expected asset directory')
    result={}
    for url in asset_inventory(manifest):
        path=(base/url[1:]).resolve()
        if not path.is_relative_to(base): raise ValueError('Asset escapes root')
        result[url]=path
    return result


def missing_asset_files(manifest,root):
    return tuple(url for url,path in asset_files(manifest,root).items() if not path.is_file())


def require_asset_files(manifest,root):
    files=asset_files(manifest,root)
    if any(not path.is_file() for path in files.values()): raise FileNotFoundError('Manifest asset missing')
    return files


def asset_file_sizes(manifest,root,*,maximum=104857600):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid asset size budget')
    result={};total=0
    for url,path in require_asset_files(manifest,root).items():
        size=path.stat().st_size;total+=size
        if total>maximum: raise ValueError('Asset size budget exceeded')
        result[url]=size
    return result


def asset_integrity(manifest,root,*,maximum=104857600):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid byte budget')
    result={};total=0
    for url,path in require_asset_files(manifest,root).items():
        digest=hashlib.sha256()
        with path.open('rb') as stream:
            while chunk:=stream.read(min(65536,maximum-total+1)):
                total+=len(chunk)
                if total>maximum: raise ValueError('Asset byte budget exceeded')
                digest.update(chunk)
        result[url]=digest.hexdigest()
    return result


def verify_integrity(manifest,root,expected,**limits):
    import hmac,re
    if not isinstance(expected,dict) or any(not isinstance(v,str) or not re.fullmatch(r'[0-9a-f]{64}',v) for v in expected.values()): raise ValueError('Invalid integrity inventory')
    actual=asset_integrity(manifest,root,**limits)
    return actual.keys()==expected.keys() and all(hmac.compare_digest(v,expected[k]) for k,v in actual.items())


def asset_release_diff(previous,current):
    a,b=map(lambda v:set(asset_inventory(v)),(previous,current))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b)),'unchanged':tuple(sorted(a&b))}


def release_preflight(manifest,root,*,maximum=104857600):
    sizes=asset_file_sizes(manifest,root,maximum=maximum)
    return {**release_report(manifest),'sizes':sizes,'total_bytes':sum(sizes.values()),'integrity':asset_integrity(manifest,root,maximum=maximum)}

def asset_dependency_graph(manifest,*,include_dynamic=False):
    rows=validate_manifest(manifest)
    if type(include_dynamic) is not bool:raise ValueError('Invalid dynamic policy')
    out={}
    for name,row in rows.items():
        deps=[]
        for field in ('imports','dynamicImports') if include_dynamic else ('imports',):
            values=row.get(field,[])
            if not isinstance(values,list) or len(values)>100 or any(not isinstance(v,str) or v not in rows for v in values):raise ValueError('Missing asset dependency')
            deps.extend(values)
        out[name]=tuple(dict.fromkeys(deps))
    return out

def asset_dependency_order(manifest,entry,*,include_dynamic=False):
    graph=asset_dependency_graph(manifest,include_dynamic=include_dynamic)
    if entry not in graph:raise KeyError(entry)
    seen=set();active=set();out=[]
    def visit(k):
        if k in active:raise ValueError('Asset dependency cycle')
        if k in seen:return
        if len(active)>=100:raise ValueError('Asset graph depth exceeded')
        active.add(k)
        for v in graph[k]:visit(v)
        active.remove(k);seen.add(k);out.append(k)
    visit(entry)
    return tuple(out)

def asset_dependency_files(manifest,entry,**options):
    return tuple(dict.fromkeys(v for k in asset_dependency_order(manifest,entry,**options) for v in entry_assets(manifest,k)))

def asset_dependency_stylesheets(manifest,entry,**options):
    return tuple(dict.fromkeys(asset_path(v) for k in asset_dependency_order(manifest,entry,**options) for v in manifest[k].get('css',[])))

def asset_dependency_preload(manifest,entry,**options):
    return tuple(asset_path(manifest[k]['file']) for k in asset_dependency_order(manifest,entry,**options) if k!=entry)

def asset_dependency_subset(manifest,entry,**options):
    return {k:manifest_entry(manifest,k) for k in asset_dependency_order(manifest,entry,**options)}

def asset_dependency_report(manifest,entry,**options):
    return {'entries':asset_dependency_order(manifest,entry,**options),'files':asset_dependency_files(manifest,entry,**options),'stylesheets':asset_dependency_stylesheets(manifest,entry,**options),'preload':asset_dependency_preload(manifest,entry,**options)}

def asset_dependency_preflight(manifest,entry,root,*,maximum=104857600,include_dynamic=False):
    subset=asset_dependency_subset(manifest,entry,include_dynamic=include_dynamic)
    return release_preflight(subset,root,maximum=maximum)

def asset_dependency_version(manifest,entry,**options):
    return asset_version(asset_dependency_subset(manifest,entry,**options))

def asset_dependency_require_version(manifest,entry,expected,**options):
    version=asset_dependency_version(manifest,entry,**options)
    if expected!=version:raise ValueError('Asset dependency version mismatch')
    return version
