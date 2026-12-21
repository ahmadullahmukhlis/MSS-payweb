import tomllib
from pathlib import Path

def verify_metadata(path,*,name,version,max_bytes=1048576,requires_python=None,required_scripts=None):
    """Validate project metadata before building a distribution."""
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216:
        raise ValueError("Invalid metadata budget")
    if requires_python is not None and (not isinstance(requires_python,str) or not requires_python.strip()):
        raise ValueError("Invalid expected Python requirement")
    if required_scripts is not None and (not isinstance(required_scripts,dict) or len(required_scripts)>1000 or any(
        not isinstance(k,str) or not k.strip() or not isinstance(v,str) or not v.strip()
        for k,v in required_scripts.items())):
        raise ValueError("Invalid script expectations")
    with Path(path).open("rb") as stream:
        raw=stream.read(max_bytes+1)
    if len(raw)>max_bytes: raise ValueError("Metadata budget exceeded")
    try:
        project=tomllib.loads(raw.decode("utf-8")).get("project")
    except (UnicodeError,tomllib.TOMLDecodeError) as exc:
        raise ValueError("Invalid project metadata") from exc
    if not isinstance(project,dict): raise ValueError("Project metadata missing")
    if project.get("name")!=name or project.get("version")!=version: raise ValueError("Distribution identity mismatch")
    for field in ("requires-python","description"):
        if not isinstance(project.get(field),str) or not project[field].strip():
            raise ValueError("Invalid or missing "+field)
    if requires_python is not None and project["requires-python"]!=requires_python:
        raise ValueError("Python requirement mismatch")
    if required_scripts is not None:
        scripts=project.get("scripts",{})
        if not isinstance(scripts,dict) or any(scripts.get(k)!=v for k,v in required_scripts.items()):
            raise ValueError("Script expectation mismatch")
    return {"name":name,"version":version,"requires_python":project["requires-python"]}

def load_project_metadata(path,*,max_bytes=1048576):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216: raise ValueError('Invalid metadata budget')
    with Path(path).open('rb') as stream: raw=stream.read(max_bytes+1)
    if len(raw)>max_bytes: raise ValueError('Metadata budget exceeded')
    try: project=tomllib.loads(raw.decode('utf-8')).get('project')
    except (UnicodeError,tomllib.TOMLDecodeError) as exc: raise ValueError('Invalid metadata') from exc
    if not isinstance(project,dict): raise ValueError('Project metadata missing')
    return project

def metadata_identity(project):
    if not isinstance(project,dict) or any(not isinstance(project.get(k),str) or not project[k].strip() for k in ('name','version','requires-python')): raise ValueError('Invalid identity')
    return {k:project[k] for k in ('name','version','requires-python')}

def metadata_scripts(project):
    rows=project.get('scripts',{})
    if not isinstance(rows,dict) or len(rows)>1000 or any(not isinstance(k,str) or not k or not isinstance(v,str) or not v for k,v in rows.items()): raise ValueError('Invalid scripts')
    return dict(rows)

def metadata_dependencies(project):
    rows=project.get('dependencies',[])
    if not isinstance(rows,list) or len(rows)>1000 or any(not isinstance(v,str) or not v.strip() for v in rows): raise ValueError('Invalid dependencies')
    return tuple(rows)

def metadata_optional_groups(project):
    rows=project.get('optional-dependencies',{})
    if not isinstance(rows,dict) or len(rows)>100 or any(not isinstance(k,str) or not k for k in rows): raise ValueError('Invalid optional groups')
    return {k:metadata_dependencies({'dependencies':v}) for k,v in rows.items()}

def metadata_missing_fields(project,fields):
    if not isinstance(project,dict) or not isinstance(fields,(tuple,list)) or len(fields)>1000 or any(not isinstance(k,str) for k in fields): raise ValueError('Invalid fields')
    return tuple(k for k in dict.fromkeys(fields) if k not in project)

def metadata_script_diff(previous,current):
    a,b=map(metadata_scripts,(previous,current))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def metadata_dependency_diff(previous,current):
    a,b=map(lambda v:set(metadata_dependencies(v)),(previous,current))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}

def metadata_release_report(path,**options):
    project=load_project_metadata(path,**options)
    return {'identity':metadata_identity(project),'scripts':metadata_scripts(project),'dependency_count':len(metadata_dependencies(project)),'optional_groups':tuple(metadata_optional_groups(project))}

def metadata_require_scripts(project,required):
    if not isinstance(required,dict) or len(required)>1000: raise ValueError('Invalid script contract')
    actual=metadata_scripts(project)
    if any(actual.get(k)!=v for k,v in required.items()): raise ValueError('Script mismatch')
    return actual
