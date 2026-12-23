from pathlib import Path
def prepare_project_directory(parent,name):
    if not isinstance(name,str) or not name.isascii() or not name or len(name)>100 or not name[0].isalpha() or any(not(c.isalnum() or c in "_-") for c in name):raise ValueError("Invalid project name")
    root=Path(parent).resolve(strict=True)
    if not root.is_dir():raise ValueError("Project parent must be a directory")
    target=root/name
    target.mkdir(mode=0o700,exist_ok=False)
    return target

def project_name(name):
    if not isinstance(name,str) or not name.isascii() or not name or len(name)>100 or not name[0].isalpha() or any(not(c.isalnum() or c in '_-') for c in name):raise ValueError('Invalid project name')
    return name

def project_target(parent,name):
    root=Path(parent).resolve(strict=True)
    if not root.is_dir():raise ValueError('Project parent must be a directory')
    return root/project_name(name)

def project_target_status(parent,name):
    target=project_target(parent,name)
    return 'unsafe' if target.is_symlink() else 'occupied' if target.exists() else 'available'

def project_relative_file(value):
    from pathlib import PurePosixPath
    if not isinstance(value,str) or not value or len(value)>512 or '\\' in value or ':' in value or any(ord(c)<32 for c in value):raise ValueError('Invalid project path')
    parts=value.split('/')
    if any(p in ('','.','..') for p in parts) or len(parts)>20:raise ValueError('Invalid project path')
    return PurePosixPath(value)

def project_payload_plan(payloads,*,max_bytes=16777216):
    if not isinstance(payloads,dict) or not 1<=len(payloads)<=1000 or type(max_bytes) is not int or not 1<=max_bytes<=67108864:raise ValueError('Invalid scaffold budget')
    rows={};total=0
    for name,data in payloads.items():
        path=project_relative_file(name)
        if not isinstance(data,bytes):raise TypeError('Expected file bytes')
        total+=len(data)
        if total>max_bytes:raise ValueError('Scaffold exceeds budget')
        rows[path]=data
    if any(parent in rows for path in rows for parent in path.parents):raise ValueError('File-directory collision')
    return rows

def project_payload_manifest(payloads,**options):
    import hashlib
    return {str(path):{'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} for path,data in project_payload_plan(payloads,**options).items()}

def scaffold_project(parent,name,payloads,**options):
    import shutil
    rows=project_payload_plan(payloads,**options);target=prepare_project_directory(parent,name)
    try:
        for relative,data in rows.items():
            path=target.joinpath(*relative.parts);path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as out:out.write(data)
    except BaseException:
        shutil.rmtree(target)
        raise
    return target

def verify_project_payloads(root,payloads,**options):
    import hashlib
    root=Path(root).resolve(strict=True);manifest=project_payload_manifest(payloads,**options);result={}
    for name,row in manifest.items():
        path=root/name
        if path.is_symlink() or not path.resolve().is_relative_to(root) or not path.is_file():result[name]='missing-or-unsafe';continue
        with path.open('rb') as stream:data=stream.read(row['bytes']+1)
        result[name]='matching' if len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256'] else 'modified'
    return result

def project_payload_digest(payloads,**options):
    import hashlib,json
    return hashlib.sha256(json.dumps(project_payload_manifest(payloads,**options),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def scaffold_confirmed_project(parent,name,payloads,*,expected,**options):
    import hmac
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(project_payload_digest(payloads,**options),expected):raise ValueError('Scaffold plan changed')
    return scaffold_project(parent,name,payloads,**options)
