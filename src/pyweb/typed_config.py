from collections.abc import Mapping
from pathlib import Path
from urllib.parse import urlsplit
from decimal import Decimal
import json,re

def required(env,key):
    if key not in env or env[key]=="":raise ValueError("Missing configuration: "+key)
    return env[key]

def text_value(env,key,default=None):
    value=env.get(key,default)
    if not isinstance(value,str):raise ValueError("Expected text: "+key)
    return value

def bool_value(env,key,default=None):
    value=env.get(key,default)
    if type(value) is bool:return value
    if isinstance(value,str) and value.lower() in ("true","false","1","0"):return value.lower() in ("true","1")
    raise ValueError("Invalid boolean: "+key)

def int_value(env,key,default=None,*,minimum=None,maximum=None):
    value=env.get(key,default)
    if type(value) is not int and not (isinstance(value,str) and re.fullmatch(r"[+-]?\d+",value)):raise ValueError("Invalid integer: "+key)
    value=int(value)
    if (minimum is not None and value<minimum) or (maximum is not None and value>maximum):raise ValueError("Out of range: "+key)
    return value

def decimal_value(env,key,default=None):
    from .model_tools import decimal
    return decimal(env.get(key,default))

def csv_value(env,key,default=""):
    return tuple(x.strip() for x in text_value(env,key,default).split(",") if x.strip())

def json_value(env,key,default="null"):
    return json.loads(text_value(env,key,default))

def choice_value(env,key,choices,default=None):
    value=text_value(env,key,default)
    if value not in choices:raise ValueError("Invalid choice: "+key)
    return value

def url_value(env,key,schemes=("https",)):
    value=required(env,key);parts=urlsplit(value)
    if parts.scheme not in schemes or not parts.hostname or parts.username or parts.password:raise ValueError("Invalid URL: "+key)
    return value

def duration_seconds(env,key):
    match=re.fullmatch(r"(\d+)(s|m|h|d)",required(env,key))
    if not match:raise ValueError("Invalid duration: "+key)
    return int(match[1])*{"s":1,"m":60,"h":3600,"d":86400}[match[2]]

def path_value(env,key,root):
    root=Path(root).resolve();path=(root/required(env,key)).resolve()
    if not path.is_relative_to(root):raise ValueError("Path outside root")
    return path

def load_schema(env,schema):
    return {name:parser(env) for name,parser in schema.items()}
