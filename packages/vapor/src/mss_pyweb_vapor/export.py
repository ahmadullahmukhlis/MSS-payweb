"""Write a reviewable SAM JSON template without deploying resources."""
from pathlib import Path
import json
from pyweb.vapor import LambdaConfig
from pyweb.vapor_schedule import manifest

def write_manifest(config,output,*,schedule_minutes=None):
    if not isinstance(config,LambdaConfig):raise TypeError("LambdaConfig required")
    target=Path(output)
    if target.suffix!=".json":raise ValueError("Expected JSON template")
    data=config.manifest() if schedule_minutes is None else manifest(config,minutes=schedule_minutes)
    raw=json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n"
    with target.open("x",encoding="utf-8") as f:f.write(raw)
    return target
