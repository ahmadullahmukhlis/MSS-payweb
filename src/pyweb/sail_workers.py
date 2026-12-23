"""Development-only worker services reusing a generated application's configuration."""
import json
from pathlib import Path
from .docker_dev import COMPOSE

def overlay(root,*,workers=1,scheduler=False):
    if type(workers) is not int or not 1<=workers<=8 or type(scheduler) is not bool:raise ValueError("Invalid worker settings")
    root=Path(root).resolve(strict=True)
    source=root/COMPOSE
    if not source.is_file() or source.is_symlink():raise ValueError("Initialize the development stack")
    config=json.loads(source.read_text(encoding="utf-8"))
    app=config.get("services",{}).get("app")
    if not isinstance(app,dict) or not isinstance(app.get("build"),dict) or app["build"].get("context")!="./pyweb-docker":raise ValueError("Expected generated app service")
    common={key:app[key] for key in ("build","working_dir","user","volumes","environment","depends_on") if key in app}
    services={f"worker-{n+1}":{**common,"command":["pyweb","queue:work"],"restart":"unless-stopped"} for n in range(workers)}
    if scheduler:services["scheduler"]={**common,"command":["pyweb","schedule:work"],"restart":"unless-stopped"}
    return {"services":services}
def write(root,**options):
    target=Path(root).resolve(strict=True)/"compose.workers.json"
    content=json.dumps(overlay(root,**options),indent=2)+"\n"
    with target.open("x",encoding="utf-8") as stream:stream.write(content)
    return target

def worker_overlay_policy(*,workers=1,scheduler=False):
    if type(workers) is not int or not 1<=workers<=8 or type(scheduler) is not bool:raise ValueError('Invalid worker settings')
    return {'workers':workers,'scheduler':scheduler}

def validate_worker_overlay(document):
    import re
    if not isinstance(document,dict) or set(document)!={'services'} or not isinstance(document['services'],dict) or not 1<=len(document['services'])<=9:raise ValueError('Invalid overlay')
    rows=document['services'];workers=[]
    for name,row in rows.items():
        if not isinstance(name,str) or not isinstance(row,dict) or not isinstance(row.get('build'),dict) or row['build'].get('context')!='./pyweb-docker' or row.get('restart')!='unless-stopped':raise ValueError('Invalid worker service')
        expected=['pyweb','schedule:work'] if name=='scheduler' else ['pyweb','queue:work']
        if row.get('command')!=expected or name!='scheduler' and not re.fullmatch(r'worker-[1-8]',name):raise ValueError('Invalid worker command')
        if set(row)-{'build','working_dir','user','volumes','environment','depends_on','command','restart'}:raise ValueError('Unexpected worker service setting')
        if name!='scheduler':workers.append(int(name.rsplit('-',1)[1]))
    if sorted(workers)!=list(range(1,len(workers)+1)) or not workers:raise ValueError('Invalid worker numbering')
    return document

def worker_overlay_names(root,**options):
    return tuple(validate_worker_overlay(overlay(root,**options))['services'])

def worker_overlay_bytes(root,**options):
    return (json.dumps(validate_worker_overlay(overlay(root,**options)),sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('utf-8')

def worker_overlay_digest(root,**options):
    import hashlib
    return hashlib.sha256(worker_overlay_bytes(root,**options)).hexdigest()

def worker_overlay_changes(root,before,after):
    a,b=(validate_worker_overlay(overlay(root,**v))['services'] for v in (before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def worker_overlay_preflight(root,**options):
    rows=validate_worker_overlay(overlay(root,**options))['services'];source=Path(root).resolve(strict=True)/COMPOSE
    with source.open('rb') as stream:raw=stream.read(1048577)
    if len(raw)>1048576:raise ValueError('Compose file exceeds budget')
    configured=json.loads(raw).get('services',{})
    if not isinstance(configured,dict) or rows.keys()&configured.keys():raise ValueError('Worker service name collision')
    return {'services':tuple(rows),'digest':worker_overlay_digest(root,**options)}

def worker_overlay_verify(root,expected,**options):
    import hmac
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(worker_overlay_digest(root,**options),expected):raise ValueError('Worker overlay changed')
    return validate_worker_overlay(overlay(root,**options))

def worker_overlay_read(root):
    path=Path(root).resolve(strict=True)/'compose.workers.json'
    if path.is_symlink() or not path.is_file():raise ValueError('Expected generated worker overlay')
    with path.open('rb') as stream:raw=stream.read(1048577)
    if len(raw)>1048576:raise ValueError('Overlay exceeds budget')
    return validate_worker_overlay(json.loads(raw))

def worker_overlay_status(root,**options):
    target=Path(root).resolve(strict=True)/'compose.workers.json';expected=validate_worker_overlay(overlay(root,**options))
    if not target.exists() and not target.is_symlink():return {'status':'missing','services':tuple(expected['services'])}
    actual=worker_overlay_read(root)
    return {'status':'matching' if actual==expected else 'changed','services':tuple(actual['services'])}
