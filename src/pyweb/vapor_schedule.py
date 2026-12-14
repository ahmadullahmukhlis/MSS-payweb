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
