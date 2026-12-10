import tomllib
from pathlib import Path
def verify_metadata(path,*,name,version):
    with Path(path).open("rb") as stream:project=tomllib.load(stream)["project"]
    if project.get("name")!=name or project.get("version")!=version:raise ValueError("Distribution identity mismatch")
    if not project.get("requires-python"):raise ValueError("Python requirement missing")
    if not project.get("description"):raise ValueError("Description missing")
    return {"name":name,"version":version,"requires_python":project["requires-python"]}
