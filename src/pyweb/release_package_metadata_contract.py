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
