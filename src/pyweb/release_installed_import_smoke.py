import subprocess,sys,re
def smoke_import(modules,*,cwd,python=sys.executable,timeout=30):
    names=tuple(modules)
    if not names or len(names)>100 or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*",n) for n in names):raise ValueError("Invalid import names")
    if type(timeout) not in (int,float) or not 0<timeout<=300:raise ValueError("Invalid timeout")
    script="import importlib,sys\nfor name in sys.argv[1:]: importlib.import_module(name)"
    result=subprocess.run([python,"-I","-c",script,*names],cwd=cwd,timeout=timeout,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
    return result.returncode==0

def import_names(modules,*,maximum=100):
    from itertools import islice
    if isinstance(modules,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=100: raise ValueError('Invalid import budget')
    rows=tuple(islice(modules,maximum+1))
    if not 1<=len(rows)<=maximum or any(not isinstance(n,str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*',n) for n in rows) or len(set(rows))!=len(rows): raise ValueError('Invalid import names')
    return rows

def import_roots(modules):
    return tuple(dict.fromkeys(v.split('.')[0] for v in import_names(modules)))

def import_group_roots(modules):
    result={}
    for v in import_names(modules): result.setdefault(v.split('.')[0],[]).append(v)
    return {k:tuple(v) for k,v in result.items()}

def import_require_names(modules,required):
    rows=import_names(modules);wanted=import_names(required)
    if not set(wanted)<=set(rows): raise ValueError('Required module absent')
    return rows

def import_manifest_digest(modules):
    import hashlib,json
    return hashlib.sha256(json.dumps(import_names(modules),separators=(',',':')).encode()).hexdigest()

def import_manifest_changes(previous,current):
    a,b=map(lambda v:set(import_names(v)),(previous,current))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}

def import_smoke_each(modules,*,cwd,python=sys.executable,timeout=30):
    rows=import_names(modules)
    return {n:smoke_import([n],cwd=cwd,python=python,timeout=timeout) for n in rows}

def import_smoke_report(modules,**options):
    rows=import_smoke_each(modules,**options)
    return {'passed':tuple(k for k,v in rows.items() if v),'failed':tuple(k for k,v in rows.items() if not v),'ready':all(rows.values())}

def require_smoke_imports(modules,**options):
    report=import_smoke_report(modules,**options)
    if not report['ready']: raise RuntimeError('Import smoke gate failed')
    return report

def import_smoke_batches(modules,*,size=10,**options):
    if type(size) is not int or not 1<=size<=100: raise ValueError('Invalid batch size')
    rows=import_names(modules)
    return tuple({'modules':rows[i:i+size],'passed':smoke_import(rows[i:i+size],**options)} for i in range(0,len(rows),size))

def import_manifest_json(modules):
    import json
    return json.dumps(import_names(modules),separators=(",",":"))

def import_manifest_parse(raw):
    import json
    if not isinstance(raw,str) or len(raw)>65536: raise ValueError("invalid manifest")
    rows=json.loads(raw)
    if not isinstance(rows,list): raise ValueError("expected module array")
    return import_names(rows)

def import_manifest_read(path):
    from pathlib import Path
    with Path(path).open("rb") as stream: data=stream.read(65537)
    if len(data)>65536: raise ValueError("manifest too large")
    return import_manifest_parse(data.decode())

def import_manifest_union(*manifests):
    return import_names(tuple(dict.fromkeys(n for rows in manifests for n in import_names(rows))))

def import_manifest_select(modules,root):
    if not isinstance(root,str) or "." in root or import_names([root])!=(root,): raise ValueError("invalid root")
    return tuple(n for n in import_names(modules) if n.split(".")[0]==root)

def import_manifest_verify(modules,digest):
    import hmac
    return hmac.compare_digest(import_manifest_digest(modules),digest)

def import_smoke_manifest(path,**options):
    return import_smoke_report(import_manifest_read(path),**options)

def import_smoke_root_report(modules,**options):
    return {root:import_smoke_report(rows,**options) for root,rows in import_group_roots(modules).items()}

def import_smoke_require_compatible(previous,current,**options):
    rows=import_require_names(current,previous)
    return require_smoke_imports(rows,**options)

def import_smoke_retry(modules,*,attempts=2,**options):
    if type(attempts) is not int or not 1<=attempts<=5: raise ValueError("invalid attempts")
    rows=import_names(modules)
    for attempt in range(1,attempts+1):
        result=import_smoke_report(rows,**options)
        if result["ready"]: break
    return {**result,"attempts":attempt}
