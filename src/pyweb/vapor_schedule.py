"""Scheduled Lambda entrypoint and SAM configuration for an explicit job."""
import re
from .vapor import LambdaConfig
def manifest(config,*,minutes=5):
    if not isinstance(config,LambdaConfig) or type(minutes) is not int or not 1<=minutes<=1440:raise ValueError("Invalid schedule")
    result=config.manifest()
    props=result["Resources"][config.name]["Properties"]
    props["Handler"]="lambda_schedule.handler"
    props["ReservedConcurrentExecutions"]=1
    props["Events"]={"Tick":{"Type":"Schedule","Properties":{"Schedule":f"rate({minutes} {'minute' if minutes==1 else 'minutes'})","Enabled":False,"Input":'{"task":"scheduled"}'}}}
    return result
def handler(callback):
    if not callable(callback):raise TypeError("Trusted scheduled callback required")
    def invoke(event,context):
        if not isinstance(event,dict) or event!={"task":"scheduled"}:raise ValueError("Unexpected scheduled event")
        if callback() is not True:raise RuntimeError("Scheduled operation unsuccessful")
        return {"completed":True}
    return invoke

import json

def schedule_task_name(name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,47}",name):
        raise ValueError("Invalid schedule task")
    return name

def schedule_rate(minutes):
    if type(minutes) is not int or not 1<=minutes<=1440: raise ValueError("Invalid schedule rate")
    return f"rate({minutes} {'minute' if minutes==1 else 'minutes'})"

def schedule_event(name,minutes,*,enabled=False):
    name=schedule_task_name(name)
    if type(enabled) is not bool: raise ValueError("Invalid schedule policy")
    return {"Type":"Schedule","Properties":{"Schedule":schedule_rate(minutes),"Enabled":enabled,"Input":json.dumps({"task":name},separators=(",",":"))}}

def schedule_catalog(schedules):
    if not isinstance(schedules,dict) or not 1<=len(schedules)<=20:
        raise ValueError("Invalid schedule catalog")
    result={}
    for name,minutes in schedules.items():
        schedule_task_name(name);schedule_rate(minutes);result[name]=minutes
    return result

def schedule_manifest(config,schedules,*,enabled=()):
    if not isinstance(config,LambdaConfig): raise TypeError("Lambda configuration required")
    rows=schedule_catalog(schedules)
    if not isinstance(enabled,(list,tuple)) or len(set(enabled))!=len(enabled) or not set(enabled)<=rows.keys():
        raise ValueError("Invalid enabled schedules")
    result=config.manifest()
    props=result["Resources"][config.name]["Properties"]
    props["Handler"]="lambda_schedule.handler"
    props["ReservedConcurrentExecutions"]=1
    props["Events"]={name:schedule_event(name,minutes,enabled=name in enabled) for name,minutes in rows.items()}
    return result

def schedule_registry(callbacks):
    if not isinstance(callbacks,dict) or not 1<=len(callbacks)<=20 or any(not callable(v) for v in callbacks.values()):
        raise ValueError("Invalid task registry")
    return {schedule_task_name(k):v for k,v in callbacks.items()}

def schedule_dispatch(callbacks,event,context=None):
    from .orm_tools import sync_call
    callbacks=schedule_registry(callbacks)
    if not isinstance(event,dict) or set(event)!={"task"} or not isinstance(event["task"],str) or event["task"] not in callbacks:
        raise ValueError("Unexpected scheduled event")
    if sync_call(callbacks[event["task"]]) is not True:
        raise RuntimeError("Scheduled operation unsuccessful")
    return {"completed":True,"task":event["task"]}

def schedule_handler(callbacks):
    rows=schedule_registry(callbacks)
    def invoke(event,context):
        return schedule_dispatch(rows,event,context)
    return invoke

def schedule_manifest_digest(config,schedules,*,enabled=()):
    import hashlib
    return hashlib.sha256(json.dumps(schedule_manifest(config,schedules,enabled=enabled),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def schedule_manifest_require_tasks(config,schedules,callbacks,*,enabled=()):
    rows=schedule_catalog(schedules);registered=schedule_registry(callbacks)
    if rows.keys()!=registered.keys(): raise ValueError("Manifest and task registry differ")
    return schedule_manifest(config,rows,enabled=enabled)
