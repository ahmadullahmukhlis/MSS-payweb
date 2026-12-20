"""Opt-in Docker Compose status table with safe subprocess invocation."""
import json
from pathlib import Path
import shutil
import subprocess
from .docker_dev import COMPOSE, DIRECTORY
from .cli_tables import show_records

def parse_status(output):
    raw=output.strip()
    if not raw:return []
    try:
        data=json.loads(raw)
    except json.JSONDecodeError:
        try:data=[json.loads(line) for line in raw.splitlines() if line.strip()]
        except json.JSONDecodeError:raise ValueError("Invalid Docker Compose status output") from None
    if isinstance(data,dict):data=[data]
    if not isinstance(data,list) or any(not isinstance(row,dict) for row in data):
        raise ValueError("Invalid Docker Compose status output")
    return [{"Service":str(row.get("Service") or "-"),"Container":str(row.get("Name") or "-"),"State":str(row.get("State") or "-"),"Health":str(row.get("Health") or "-")} for row in data]

def docker_status(root,*,as_json=False,color_mode=None,stream=None):
    root=Path(root).resolve()
    if not (root/COMPOSE).is_file() or not (root/DIRECTORY/"dev.env").is_file():
        raise ValueError("Run pyweb docker:init first")
    docker=shutil.which("docker")
    if not docker:raise ValueError("Docker Engine and Compose v2 are required")
    result=subprocess.run([docker,"compose","--project-directory",str(root),"--env-file",str(root/DIRECTORY/"dev.env"),"-f",str(root/COMPOSE),"ps","--all","--format","json"],cwd=root,stdout=subprocess.PIPE,text=True,check=False)
    if result.returncode:return result.returncode
    records=parse_status(result.stdout)
    show_records("Docker Compose services",("Service","Container","State","Health"),records,as_json=as_json,color_mode=color_mode,stream=stream)
    return 0
