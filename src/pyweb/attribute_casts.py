from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID
import base64, json, re
from enum import Enum

def integer(value):
    if type(value) is int: return value
    if isinstance(value,str) and re.fullmatch(r"[+-]?[0-9]+",value): return int(value)
    raise ValueError("Expected integer")

def unsigned(value):
    result=integer(value)
    if result<0: raise ValueError("Expected unsigned integer")
    return result

def bounded_integer(value, minimum, maximum):
    result=integer(value)
    if not minimum<=result<=maximum: raise ValueError("Integer outside range")
    return result

def fixed_decimal(value, places=2):
    from .model_tools import decimal
    if type(places) is not int or not 0<=places<=12: raise ValueError("Invalid precision")
    return decimal(value).quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP)

def calendar_date(value):
    if type(value) is date: return value
    if not isinstance(value,str): raise ValueError("Expected ISO date")
    return date.fromisoformat(value)

def utc_datetime(value):
    result=datetime.fromisoformat(value) if isinstance(value,str) else value
    if not isinstance(result,datetime) or result.utcoffset() is None: raise ValueError("Expected aware datetime")
    return result.astimezone(timezone.utc)

def uuid_value(value):
    return value if isinstance(value,UUID) else UUID(str(value))

def enum_value(value, enum_type):
    if not isinstance(enum_type,type) or not issubclass(enum_type,Enum): raise TypeError("Expected enum")
    return enum_type(value)

def json_object(value):
    result=json.loads(value) if isinstance(value,str) else value
    if not isinstance(result,dict): raise ValueError("Expected object")
    return json.loads(json.dumps(result,allow_nan=False))

def json_array(value):
    result=json.loads(value) if isinstance(value,str) else value
    if not isinstance(result,list): raise ValueError("Expected array")
    return json.loads(json.dumps(result,allow_nan=False))

def binary_value(value):
    if isinstance(value,bytes): return value
    if not isinstance(value,str): raise TypeError("Expected base64")
    return base64.b64decode(value,validate=True)

def nullable(cast):
    return lambda value: None if value is None else cast(value)

def boolean_strict(value):
    if type(value) is not bool: raise ValueError('Expected boolean')
    return value

def finite_float(value):
    import math
    if type(value) not in (int,float) and not isinstance(value,str): raise ValueError('Expected numeric value')
    result=float(value)
    if not math.isfinite(result): raise ValueError('Expected finite float')
    return result

def nonempty_string(value):
    if not isinstance(value,str) or not value.strip(): raise ValueError('Expected nonempty text')
    return value

def time_value(value):
    from datetime import time
    if isinstance(value,time): return value
    if not isinstance(value,str): raise ValueError('Expected ISO time')
    return time.fromisoformat(value)

def timestamp_seconds(value):
    result=integer(value)
    return datetime.fromtimestamp(result,timezone.utc)

def ip_address_value(value):
    from ipaddress import ip_address
    if not isinstance(value,str): raise ValueError('Expected IP address text')
    return ip_address(value)

def network_value(value):
    from ipaddress import ip_network
    if not isinstance(value,str): raise ValueError('Expected network text')
    return ip_network(value,strict=True)

def enum_name(value,enum_type):
    if not isinstance(enum_type,type) or not issubclass(enum_type,Enum) or not isinstance(value,str): raise ValueError('Expected enum member name')
    try: return enum_type[value]
    except KeyError: raise ValueError('Unknown enum member') from None

def list_of(value,cast):
    if not isinstance(value,list) or not callable(cast): raise TypeError('Expected list and cast')
    return [cast(item) for item in value]

def mapping_values(value,cast):
    if not isinstance(value,dict) or any(not isinstance(k,str) for k in value) or not callable(cast): raise TypeError('Expected mapping and cast')
    return {k:cast(item) for k,item in value.items()}
