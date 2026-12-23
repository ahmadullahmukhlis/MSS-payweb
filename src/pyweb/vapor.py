"""Opt-in Lambda adapter and bounded AWS SAM configuration."""
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class LambdaConfig:
    name:str
    memory:int=512
    timeout:int=29
    architecture:str="arm64"
    def __post_init__(self):
        if not isinstance(self.name,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,47}",self.name):raise ValueError("Invalid function name")
        if type(self.memory) is not int or not 128<=self.memory<=10240 or type(self.timeout) is not int or not 1<=self.timeout<=29:
            raise ValueError("Invalid Lambda limits")
        if self.architecture not in ("arm64","x86_64"):raise ValueError("Invalid Lambda architecture")
    def manifest(self):
        return {"AWSTemplateFormatVersion":"2010-09-09","Transform":"AWS::Serverless-2016-10-31",
            "Resources":{self.name:{"Type":"AWS::Serverless::Function","Properties":{
                "CodeUri":".","Handler":"lambda_entry.handler","Runtime":"python3.12",
                "MemorySize":self.memory,"Timeout":self.timeout,"Architectures":[self.architecture],
                "Environment":{"Variables":{"APP_ENV":"production","APP_DEBUG":"false"}}}}}}

def handler(app,*,factory=None,lifespan="off"):
    if lifespan not in ("auto","on","off"):raise ValueError("Invalid lifespan policy")
    if not callable(app):raise TypeError("ASGI application required")
    if factory is None:
        from mangum import Mangum
        factory=Mangum
    return factory(app,lifespan=lifespan)

import json

def lambda_runtime(runtime):
    if runtime not in ("python3.11","python3.12","python3.13"): raise ValueError("Unsupported runtime")
    return runtime

def lambda_code_uri(uri):
    from pathlib import PurePosixPath
    if not isinstance(uri,str) or not uri or len(uri)>200 or not re.fullmatch(r"[A-Za-z0-9._/-]+",uri) or uri.startswith("/") or ".." in PurePosixPath(uri).parts: raise ValueError("Invalid local code URI")
    return uri

def lambda_handler_name(value):
    if not isinstance(value,str) or len(value)>200 or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+",value): raise ValueError("Invalid handler")
    return value

def lambda_environment(values):
    if not isinstance(values,dict) or len(values)>50 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{1,127}",k) or k.startswith("AWS_") or k in ("APP_ENV","APP_DEBUG") or not isinstance(v,str) or len(v)>2048 or "\x00" in v for k,v in values.items()): raise ValueError("Invalid environment")
    result={"APP_ENV":"production","APP_DEBUG":"false",**values}
    if sum(len(k.encode())+len(v.encode()) for k,v in result.items())>3500: raise ValueError("Environment budget exceeded")
    return result

def lambda_properties(config,*,runtime="python3.12",code_uri=".",entrypoint="lambda_entry.handler",environment=None,concurrency=None):
    if not isinstance(config,LambdaConfig): raise TypeError("Lambda configuration required")
    props=config.manifest()["Resources"][config.name]["Properties"]
    props.update({"Runtime":lambda_runtime(runtime),"CodeUri":lambda_code_uri(code_uri),"Handler":lambda_handler_name(entrypoint),"Environment":{"Variables":lambda_environment({} if environment is None else environment)}})
    if concurrency is not None:
        if type(concurrency) is not int or not 1<=concurrency<=1000: raise ValueError("Invalid concurrency")
        props["ReservedConcurrentExecutions"]=concurrency
    return props

def lambda_profile_manifest(config,**options):
    result=config.manifest()
    result["Resources"][config.name]["Properties"]=lambda_properties(config,**options)
    return result

def lambda_manifest_batch(configs):
    if not isinstance(configs,(list,tuple)) or not 1<=len(configs)<=20 or any(not isinstance(v,LambdaConfig) for v in configs) or len({v.name for v in configs})!=len(configs): raise ValueError("Invalid function inventory")
    return {"AWSTemplateFormatVersion":"2010-09-09","Transform":"AWS::Serverless-2016-10-31","Resources":{c.name:c.manifest()["Resources"][c.name] for c in configs}}

def lambda_manifest_digest(config,**options):
    import hashlib
    return hashlib.sha256(json.dumps(lambda_profile_manifest(config,**options),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def lambda_profile_report(config,**options):
    props=lambda_properties(config,**options)
    return {"name":config.name,"runtime":props["Runtime"],"memory":props["MemorySize"],"timeout":props["Timeout"],"environment_keys":tuple(sorted(props["Environment"]["Variables"])),"concurrency":props.get("ReservedConcurrentExecutions")}

def lambda_profile_changes(config,before,after):
    if not isinstance(before,dict) or not isinstance(after,dict): raise ValueError("Expected profile mappings")
    a,b=lambda_properties(config,**before),lambda_properties(config,**after)
    # Report property names only, not configuration values or secrets.
    return tuple(sorted(k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)))
