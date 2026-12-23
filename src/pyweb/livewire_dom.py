"""Install an opt-in DOM controller alongside the existing reactive transport."""
from pathlib import Path
from importlib.resources import files
def install(directory):
    root=Path(directory).resolve(strict=True)
    if not (root/"livewire.mjs").is_file():raise ValueError("Install livewire browser transport first")
    target=root/"livewire-dom.mjs"
    with target.open("x",encoding="utf-8") as stream:
        stream.write(files("pyweb").joinpath("templates","livewire_dom","controller.mjs.tmpl").read_text(encoding="utf-8"))
    return target

def browser_asset_names():
    return ('livewire.mjs','livewire-dom.mjs','echo.mjs')

def browser_asset_source(name):
    sources={'livewire.mjs':('livewire','client.mjs.tmpl'),'livewire-dom.mjs':('livewire_dom','controller.mjs.tmpl'),'echo.mjs':('echo','echo.mjs.tmpl')}
    if name not in sources:raise ValueError('Unknown browser asset')
    return files('pyweb').joinpath('templates',*sources[name]).read_bytes()

def browser_asset_selection(names):
    if not isinstance(names,(tuple,list)) or not names or any(n not in browser_asset_names() for n in names) or len(set(names))!=len(names):raise ValueError('Invalid asset selection')
    return tuple(n for n in browser_asset_names() if n in names)

def browser_asset_manifest(names):
    import hashlib
    return {n:{'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for n in browser_asset_selection(names) for raw in [browser_asset_source(n)]}

def browser_asset_status(directory,names):
    import hashlib
    root=Path(directory).resolve(strict=True)
    if not root.is_dir():raise ValueError('Expected asset directory')
    result={}
    for name,expected in browser_asset_manifest(names).items():
        path=root/name
        if path.is_symlink() or path.exists() and not path.is_file():result[name]='unsafe'
        elif not path.exists():result[name]='missing'
        else:
            with path.open('rb') as stream:raw=stream.read(expected['bytes']+1)
            result[name]='matching' if len(raw)==expected['bytes'] and hashlib.sha256(raw).hexdigest()==expected['sha256'] else 'modified'
    return result

def browser_asset_preflight(directory,names):
    rows=browser_asset_selection(names)
    status=browser_asset_status(directory,rows)
    if 'livewire-dom.mjs' in rows and 'livewire.mjs' not in rows and browser_asset_status(directory,['livewire.mjs'])['livewire.mjs']!='matching':raise ValueError('Install matching transport first')
    if any(v in ('modified','unsafe') for v in status.values()):raise FileExistsError('Existing asset requires review')
    return status

def install_browser_bundle(directory,names):
    root=Path(directory).resolve(strict=True);status=browser_asset_preflight(root,names);created=[]
    try:
        for name,state in status.items():
            if state=='matching':continue
            target=root/name
            with target.open('xb') as stream:
                created.append(target);stream.write(browser_asset_source(name))
    except BaseException:
        for target in reversed(created):target.unlink(missing_ok=True)
        raise
    return {'created':tuple(p.name for p in created),'retained':tuple(n for n,v in status.items() if v=='matching')}

def require_browser_bundle(directory,names):
    status=browser_asset_status(directory,names)
    if any(v!='matching' for v in status.values()):raise ValueError('Browser assets incomplete or modified')
    return browser_asset_manifest(names)

def browser_bundle_digest(names):
    import hashlib,json
    return hashlib.sha256(json.dumps(browser_asset_manifest(names),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def install_confirmed_browser_bundle(directory,names,*,expected):
    import hmac
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(browser_bundle_digest(names),expected):raise ValueError('Browser bundle changed')
    return install_browser_bundle(directory,names)
