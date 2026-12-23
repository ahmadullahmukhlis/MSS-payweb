from importlib.resources import files
from pathlib import Path,PurePosixPath
import hashlib,json,os,tempfile

def publish_relative(value):
    if not isinstance(value,str) or not 1<=len(value)<=512 or '\\' in value or ':' in value or any(ord(c)<32 or ord(c)==127 for c in value) or any(v in ('','.','..') for v in value.split('/')):raise ValueError('Invalid publication path')
    return PurePosixPath(value)

def publish_selection(mapping):
    if not isinstance(mapping,dict) or not 1<=len(mapping)<=500:raise ValueError('Invalid asset mapping')
    rows={publish_relative(k):publish_relative(v) for k,v in mapping.items()}
    if len(set(rows.values()))!=len(rows) or any(p in rows.values() for dest in rows.values() for p in dest.parents):raise ValueError('Publication path collision')
    return rows

def publish_payloads(package,mapping,*,max_bytes=16777216):
    if type(max_bytes) is not int or not 1<=max_bytes<=67108864:raise ValueError('Invalid byte budget')
    root=files(package);result={};total=0
    for src,dest in publish_selection(mapping).items():
        resource=root.joinpath(*src.parts)
        if not resource.is_file():raise FileNotFoundError(str(src))
        with resource.open('rb') as stream:raw=stream.read(max_bytes-total+1)
        total+=len(raw)
        if total>max_bytes:raise ValueError('Publication exceeds budget')
        result[str(dest)]=raw
    return result

def publish_manifest(payloads):
    if not isinstance(payloads,dict) or not 1<=len(payloads)<=500 or any(type(v) is not bytes for v in payloads.values()):raise ValueError('Invalid payloads')
    publish_selection({k:k for k in payloads})
    return {k:{'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for k,v in payloads.items()}

def publish_digest(payloads):
    return hashlib.sha256(json.dumps(publish_manifest(payloads),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def publish_target(root,name):
    root=Path(root).resolve(strict=True);relative=publish_relative(name);path=root
    if not root.is_dir():raise ValueError('Expected publication root')
    for part in relative.parts:
        path=path/part
        if path.is_symlink():raise ValueError('Symbolic link forbidden')
    if not path.resolve().is_relative_to(root):raise ValueError('Publication escaped root')
    return path

def publish_plan(root,payloads):
    manifest=publish_manifest(payloads);result={}
    for name,row in manifest.items():
        path=publish_target(root,name)
        if not path.exists():state='missing'
        elif not path.is_file():state='collision'
        else:
            with path.open('rb') as stream:raw=stream.read(row['bytes']+1)
            state='matching' if len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'] else 'modified'
        result[name]={**row,'state':state}
    return result

def publish_assets(root,payloads):
    plan=publish_plan(root,payloads)
    if any(v['state'] not in ('missing','matching') for v in plan.values()):raise FileExistsError('Publication would overwrite user content')
    created=[]
    try:
        for name,row in plan.items():
            if row['state']=='matching':continue
            path=publish_target(root,name);path.parent.mkdir(parents=True,exist_ok=True);path=publish_target(root,name)
            with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as temp:
                temp.write(payloads[name]);temp.flush();os.fsync(temp.fileno());staged=Path(temp.name)
            try:os.link(staged,path);created.append(path)
            finally:staged.unlink(missing_ok=True)
    except BaseException:
        for path in reversed(created):path.unlink(missing_ok=True)
        raise
    return {'created':tuple(k for k,v in plan.items() if v['state']=='missing'),'retained':tuple(k for k,v in plan.items() if v['state']=='matching')}

def publish_confirmed(root,payloads,*,expected):
    import hmac
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(publish_digest(payloads),expected):raise ValueError('Publication changed')
    return publish_assets(root,payloads)

def publish_package(package,root,mapping,*,expected=None,max_bytes=16777216):
    payloads=publish_payloads(package,mapping,max_bytes=max_bytes)
    return publish_assets(root,payloads) if expected is None else publish_confirmed(root,payloads,expected=expected)
