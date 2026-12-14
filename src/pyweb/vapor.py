"""Opt-in Lambda adapter and bounded AWS SAM configuration."""
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class LambdaConfig:
    name:str
    memory:int=512
    timeout:int=30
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
