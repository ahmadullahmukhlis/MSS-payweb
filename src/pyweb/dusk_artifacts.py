"""Explicit test-only failure capture with safe filenames and bounded console storage."""
from contextlib import contextmanager
from pathlib import Path
import json,re,secrets
def _private_write(path,data):
    import os
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        with os.fdopen(fd,"wb") as stream:stream.write(data)
    except BaseException:
        path.unlink(missing_ok=True)
        raise

@contextmanager
def capture_failure(browser,directory,*,label="browser",screenshot=False):
    if not isinstance(label,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",label) or type(screenshot) is not bool:raise ValueError("Invalid capture options")
    root=Path(directory).resolve(strict=True)
    if not root.is_dir():raise ValueError("Expected artifact directory")
    page=browser.page;events=[]
    def collect(message):
        if len(events)<100:
            # Deliberately omit console contents, URLs, stack traces and credentials.
            kind=message.type
            events.append(kind if kind in ("error","warning","log","info","debug") else "other")
    page.on("console",collect)
    try:yield browser
    except Exception:
        name=label+"-"+secrets.token_hex(8)
        try:
            _private_write(root/(name+".json"),json.dumps({"console_types":events}).encode("utf-8"))
            if screenshot:
                image=page.screenshot(full_page=False,timeout=5000)
                if isinstance(image,bytes) and len(image)<=8388608:
                    _private_write(root/(name+".png"),image)
        except Exception:pass
        raise
    finally:
        import sys
        active_error=sys.exc_info()[0] is not None
        try:page.remove_listener("console",collect)
        except Exception:
            if not active_error:raise

def artifact_root(directory):
    root=Path(directory).resolve(strict=True)
    if not root.is_dir():raise ValueError('Expected artifact directory')
    return root

def artifact_name(name):
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}-[a-f0-9]{16}\.(?:json|png)',name):raise ValueError('Invalid artifact name')
    return name

def artifact_path(directory,name):
    path=artifact_root(directory)/artifact_name(name)
    if path.is_symlink() or not path.is_file():raise ValueError('Artifact unavailable')
    return path

def artifact_inventory(directory,*,maximum=1000,scan_limit=20000):
    if type(scan_limit) is not int or not 1<=scan_limit<=100000:raise ValueError('Invalid scan budget')
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError('Invalid inventory budget')
    rows=[]
    for index,path in enumerate(artifact_root(directory).iterdir()):
        if index>=scan_limit:raise ValueError('Artifact scan budget exceeded')
        if path.is_symlink() or not path.is_file():continue
        try:artifact_name(path.name)
        except ValueError:continue
        rows.append(path.name)
        if len(rows)>maximum:raise ValueError('Artifact budget exceeded')
    return tuple(sorted(rows))

def read_console_types(directory,name):
    path=artifact_path(directory,name)
    if path.suffix!='.json':raise ValueError('Expected console artifact')
    with path.open('rb') as stream:raw=stream.read(16385)
    if len(raw)>16384:raise ValueError('Artifact too large')
    from .http_json_body_strict import decode_strict_json
    data=decode_strict_json(raw,max_bytes=16384)
    if not isinstance(data,dict) or set(data)!={'console_types'} or not isinstance(data['console_types'],list) or len(data['console_types'])>100 or any(v not in ('error','warning','log','info','debug','other') for v in data['console_types']):raise ValueError('Invalid console artifact')
    return tuple(data['console_types'])

def console_summary(directory,name):
    from collections import Counter
    return dict(Counter(read_console_types(directory,name)))

def artifact_size(directory,name):
    return artifact_path(directory,name).stat().st_size

def artifact_report(directory,*,maximum=1000,scan_limit=20000):
    return tuple({'name':name,'bytes':artifact_size(directory,name)} for name in artifact_inventory(directory,maximum=maximum,scan_limit=scan_limit))

def retention_candidates(directory,*,before,maximum=1000,scan_limit=20000):
    import math
    if type(before) not in (int,float) or not math.isfinite(before):raise ValueError('Invalid timestamp')
    return tuple(name for name in artifact_inventory(directory,maximum=maximum,scan_limit=scan_limit) if artifact_path(directory,name).stat().st_mtime<before)

def remove_artifacts(directory,names,*,confirm=False):
    if confirm is not True:raise ValueError('Explicit confirmation required')
    if not isinstance(names,(list,tuple)) or len(names)>1000 or any(not isinstance(name,str) for name in names) or len(set(names))!=len(names):raise ValueError('Invalid selection')
    paths=tuple(artifact_path(directory,name) for name in names)
    for path in paths:path.unlink()
    return len(paths)
