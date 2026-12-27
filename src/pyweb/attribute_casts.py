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
    if type(minimum) is not int or type(maximum) is not int or minimum>maximum:
        raise ValueError("Invalid integer bounds")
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

def bounded_string(value,maximum,*,minimum=0):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum or not isinstance(value,str) or not minimum<=len(value)<=maximum: raise ValueError('Invalid text length')
    return value

def choice(value,choices):
    if not isinstance(choices,(list,tuple)) or not 1<=len(choices)<=100 or not any(type(value) is type(c) and value==c for c in choices): raise ValueError('Invalid choice')
    return value

def strict_json_object(value):
    from .json_serialization import load_object,dumps
    return load_object(value if isinstance(value,(str,bytes)) else dumps(value))

def strict_json_array(value):
    from .json_serialization import load_array,dumps
    return load_array(value if isinstance(value,(str,bytes)) else dumps(value))

def tuple_of(value,cast,*,maximum=100):
    if not isinstance(value,(tuple,list)) or type(maximum) is not int or not 1<=maximum<=10000 or len(value)>maximum or not callable(cast): raise ValueError('Invalid collection cast')
    from .orm_tools import sync_call
    return tuple(sync_call(cast,item) for item in value)

def compose(*casts):
    if not 1<=len(casts)<=32 or any(not callable(c) for c in casts): raise ValueError('Invalid cast composition')
    from .orm_tools import sync_call
    def cast(value):
        for c in casts: value=sync_call(c,value)
        return value
    return cast

def mapping_of(value,key_cast,value_cast,*,maximum=100):
    if not isinstance(value,dict) or type(maximum) is not int or not 1<=maximum<=10000 or len(value)>maximum or not callable(key_cast) or not callable(value_cast): raise ValueError('Invalid object cast')
    from .orm_tools import sync_call
    result={}
    for key,item in value.items():
        converted=sync_call(key_cast,key)
        if converted in result: raise ValueError('Duplicate cast key')
        result[converted]=sync_call(value_cast,item)
    return result

def positive_integer(value):
    result=integer(value)
    if result<1: raise ValueError('Expected positive integer')
    return result

def nonnegative_decimal(value):
    from .model_tools import decimal
    result=decimal(value)
    if result<0: raise ValueError('Expected nonnegative decimal')
    return result

def one_or_many(value,cast,*,maximum=100):
    items=value if isinstance(value,(list,tuple)) else [value]
    return tuple_of(items,cast,maximum=maximum)

def casefolded_string(value):
    if not isinstance(value,str): raise ValueError('Expected string')
    return value.casefold()

def trimmed_string(value):
    if not isinstance(value,str): raise ValueError('Expected string')
    return value.strip()

def normalized_string(value,form='NFC'):
    import unicodedata
    if not isinstance(value,str) or form not in ('NFC','NFD','NFKC','NFKD'): raise ValueError('Invalid normalization')
    return unicodedata.normalize(form,value)

def hex_bytes(value,*,maximum=1048576):
    import re
    if type(maximum) is not int or not 1<=maximum<=1048576 or not isinstance(value,str) or len(value)>2*maximum or len(value)%2 or not re.fullmatch(r'[a-fA-F0-9]*',value): raise ValueError('Invalid hexadecimal bytes')
    return bytes.fromhex(value)

def base64_bytes(value,*,maximum=1048576):
    import base64
    if type(maximum) is not int or not 1<=maximum<=1048576 or not isinstance(value,str) or len(value)>4*((maximum+2)//3): raise ValueError('Invalid base64 budget')
    try: raw=base64.b64decode(value,validate=True)
    except (ValueError,TypeError): raise ValueError('Invalid base64') from None
    if len(raw)>maximum or base64.b64encode(raw).decode('ascii')!=value: raise ValueError('Invalid canonical base64')
    return raw

def strict_uuid4(value):
    from uuid import UUID,RFC_4122
    if not isinstance(value,str): raise ValueError('Expected UUID string')
    result=UUID(value)
    if str(result)!=value or result.version!=4 or result.variant!=RFC_4122: raise ValueError('Expected canonical UUIDv4')
    return result

def currency_code(value):
    import re
    if not isinstance(value,str) or not re.fullmatch(r'[A-Z]{3}',value): raise ValueError('Expected currency code syntax')
    return value

def country_code(value):
    import re
    if not isinstance(value,str) or not re.fullmatch(r'[A-Z]{2}',value): raise ValueError('Expected country code syntax')
    return value

def http_status(value):
    if type(value) is not int or not 100<=value<=599: raise ValueError('Expected HTTP status')
    return value

def port_number(value):
    if type(value) is not int or not 1<=value<=65535: raise ValueError('Expected port number')
    return value


def strict_integer(value):
    if type(value) is not int:
        raise ValueError("Expected integer")
    return value


def strict_float(value):
    from math import isfinite
    if type(value) is not float or not isfinite(value):
        raise ValueError("Expected finite float")
    return value


def ascii_string(value):
    if not isinstance(value, str) or not value.isascii():
        raise ValueError("Expected ASCII string")
    return value


def utf8_string(value, *, maximum=4096):
    if type(maximum) is not int or not 0 <= maximum <= 1048576:
        raise ValueError("Invalid byte budget")
    if not isinstance(value, str) or len(value.encode("utf-8")) > maximum:
        raise ValueError("Invalid UTF-8 string")
    return value


def percentage(value):
    from .model_tools import decimal
    result = decimal(value)
    if not Decimal(0) <= result <= Decimal(100):
        raise ValueError("Expected percentage from 0 to 100")
    return result


def bounded_list(value, cast, *, minimum=0, maximum=100):
    if type(minimum) is not int or type(maximum) is not int or not 0 <= minimum <= maximum <= 10000:
        raise ValueError("Invalid list bounds")
    if not isinstance(value, list) or not minimum <= len(value) <= maximum or not callable(cast):
        raise ValueError("Invalid list input")
    from .orm_tools import sync_call
    return [sync_call(cast, item) for item in value]


def distinct_tuple(value, cast, *, maximum=100):
    items = tuple_of(value, cast, maximum=maximum)
    try:
        unique = set(items)
    except TypeError:
        raise ValueError("Expected hashable cast results") from None
    if len(unique) != len(items):
        raise ValueError("Duplicate cast values")
    return items


def pair_of(value, first_cast, second_cast):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError("Expected pair")
    from .orm_tools import sync_call
    return sync_call(first_cast, value[0]), sync_call(second_cast, value[1])


def canonical_date(value):
    if not isinstance(value, str):
        raise ValueError("Expected date string")
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Expected canonical ISO date")
    return parsed


def timestamp_milliseconds(value):
    from datetime import timedelta
    return datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=integer(value))


def signed_int64(value):
    return bounded_integer(value,-2**63,2**63-1)

def unsigned_int32(value):
    return bounded_integer(value,0,2**32-1)

def basis_points(value):
    return bounded_integer(value,0,10000)

def slug_value(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",value) or len(value)>255:
        raise ValueError("Invalid slug")
    return value

def sha256_value(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9a-fA-F]{64}",value):
        raise ValueError("Invalid SHA-256 digest")
    return value.lower()

def duration_seconds(value,*,maximum=31536000):
    if type(maximum) is not int or not 0<=maximum<=31536000:
        raise ValueError("Invalid duration budget")
    return bounded_integer(value,0,maximum)

def month_value(value):
    return bounded_integer(value,1,12)

def iso_weekday(value):
    return bounded_integer(value,1,7)

def timezone_value(value):
    from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
    if not isinstance(value,str) or not 1<=len(value)<=128:
        raise ValueError("Invalid timezone")
    try:
        return ZoneInfo(value)
    except (ZoneInfoNotFoundError,ValueError):
        raise ValueError("Unknown timezone") from None

def strict_json_scalar(value):
    from .json_serialization import dumps
    if value is not None and type(value) not in (bool,int,float,str):
        raise ValueError("Expected JSON scalar")
    dumps(value)
    return value


def base64url_bytes(value, *, maximum=1048576):
    """Decode canonical unpadded URL-safe base64 within a byte budget."""
    import base64
    import re
    if type(maximum) is not int or not 0 <= maximum <= 1048576:
        raise ValueError("Invalid byte budget")
    if not isinstance(value, str) or len(value) > 4*((maximum+2)//3) or not re.fullmatch(r"[A-Za-z0-9_-]*", value):
        raise ValueError("Invalid base64url text")
    try:
        raw = base64.b64decode(value + "="*(-len(value)%4), altchars=b"-_", validate=True)
    except ValueError:
        raise ValueError("Invalid base64url text") from None
    if len(raw) > maximum or base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=") != value:
        raise ValueError("Invalid canonical base64url")
    return raw

def record_cast(value, casts, *, required=(), reject_unknown=True):
    """Cast a named record using a bounded explicit field schema."""
    from .orm_tools import sync_call
    if not isinstance(casts, dict) or len(casts)>100 or any(
            not isinstance(k,str) or not k or not callable(fn) for k,fn in casts.items()):
        raise ValueError("Invalid cast schema")
    if not isinstance(required,(list,tuple)) or any(not isinstance(k,str) or k not in casts for k in required):
        raise ValueError("Invalid required fields")
    if type(reject_unknown) is not bool or not isinstance(value,dict) or len(value)>100:
        raise ValueError("Invalid record")
    if any(not isinstance(k,str) for k in value) or any(k not in value for k in required):
        raise ValueError("Invalid record fields")
    if reject_unknown and set(value)-set(casts):
        raise ValueError("Unknown record field")
    return {k:sync_call(fn,value[k]) for k,fn in casts.items() if k in value}

def record_cast_defaults(value, casts, *, defaults, required=(), reject_unknown=True):
    """Apply explicit missing-field defaults before record casting; preserve nulls."""
    from copy import deepcopy
    if not isinstance(defaults,dict) or not isinstance(casts,dict) or len(defaults)>100 or set(defaults)-set(casts):
        raise ValueError("Invalid cast defaults")
    if not isinstance(value,dict):
        raise ValueError("Invalid record")
    return record_cast({**deepcopy(defaults),**value},casts,required=required,reject_unknown=reject_unknown)

def tagged_record_cast(value, discriminator, variants):
    """Cast a record using a strict, explicitly selected variant schema."""
    if not isinstance(value,dict) or not isinstance(discriminator,str) or not discriminator:
        raise ValueError("Invalid tagged record")
    if not isinstance(variants,dict) or not 1<=len(variants)<=100 or any(
            not isinstance(tag,str) or not isinstance(schema,dict) or discriminator in schema
            for tag,schema in variants.items()):
        raise ValueError("Invalid variant schema")
    tag=value.get(discriminator)
    if not isinstance(tag,str) or tag not in variants:
        raise ValueError("Unknown discriminator")
    fields={k:v for k,v in value.items() if k!=discriminator}
    return {discriminator:tag,**record_cast(fields,variants[tag],required=list(variants[tag]))}
