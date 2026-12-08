import json
import os
import tempfile
from pathlib import Path
from .config import Settings

def save(settings,path):
    path=Path(path)
    payload={"name":settings.name,"environment":settings.environment,"debug":settings.debug,"cors_origins":list(settings.cors_origins)}
    fd,temp=tempfile.mkstemp(dir=path.parent,prefix=".config-")
    try:
        with os.fdopen(fd,"w") as file:json.dump(payload,file,allow_nan=False)
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def load(path,*,database_url):
    with Path(path).open("rb") as file:raw=file.read(65537)
    if len(raw)>65536:raise ValueError("Snapshot too large")
    data=json.loads(raw)
    if set(data)!={"name","environment","debug","cors_origins"} or type(data["debug"]) is not bool or not all(isinstance(data[k],str) for k in ("name","environment")) or not isinstance(data["cors_origins"],list) or not all(isinstance(x,str) for x in data["cors_origins"]):raise ValueError("Invalid snapshot")
    return Settings(name=data["name"],environment=data["environment"],debug=data["debug"],database_url=database_url,cors_origins=tuple(data["cors_origins"]))
