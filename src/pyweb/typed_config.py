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

def bounded_text(env,key,default=None,*,maximum=1024):
    if type(maximum) is not int or maximum<1:raise ValueError("Invalid text budget")
    value=text_value(env,key,default)
    if not value.strip() or len(value.encode("utf-8"))>maximum:raise ValueError("Invalid configuration text: "+key)
    return value

def port_value(env,key,default=None):
    return int_value(env,key,default,minimum=1,maximum=65535)

def percentage_value(env,key,default=None):
    value=Decimal(text_value(env,key,default))
    if not value.is_finite() or not 0<=value<=100:raise ValueError("Invalid percentage")
    return value

def byte_size_value(env,key):
    match=re.fullmatch(r"([0-9]{1,12})(B|KiB|MiB|GiB)",required(env,key))
    if not match:raise ValueError("Invalid byte size")
    return int(match[1])*{"B":1,"KiB":1024,"MiB":1048576,"GiB":1073741824}[match[2]]

def timezone_value(env,key,default=None):
    from zoneinfo import ZoneInfo
    return ZoneInfo(text_value(env,key,default))

def network_value(env,key):
    import ipaddress
    return ipaddress.ip_network(text_value(env,key),strict=True)

def unique_csv_value(env,key,default=""):
    values=csv_value(env,key,default)
    if len(set(values))!=len(values):raise ValueError("Duplicate configuration value")
    return values

def mapping_value(env,key,default="{}"):
    from .validation_catalog import _strict_json
    value=_strict_json(text_value(env,key,default))
    if not isinstance(value,dict):raise ValueError("Expected object")
    return value

def list_value(env,key,default="[]"):
    from .validation_catalog import _strict_json
    value=_strict_json(text_value(env,key,default))
    if not isinstance(value,list):raise ValueError("Expected array")
    return value

def enum_value(env,key,enum,default=None):
    from enum import Enum
    if not isinstance(enum,type) or not issubclass(enum,Enum):raise TypeError("Expected enum")
    return enum(text_value(env,key,default))
