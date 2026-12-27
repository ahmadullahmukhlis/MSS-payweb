"""Additional strict, declarative validation rules."""
import re,json,ipaddress,uuid,math
from datetime import date, datetime
from decimal import Decimal,InvalidOperation
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

def _uuid(v):
    if not isinstance(v,str):return False
    try:return str(uuid.UUID(v))==v.lower()
    except ValueError:return False
def _ip(v):
    if not isinstance(v,str):return None
    try:return ipaddress.ip_address(v).version
    except ValueError:return None
def _strict_json(value):
    if not isinstance(value,str) or len(value)>1048576 or len(value.encode("utf-8"))>1048576:
        raise ValueError("Invalid JSON input budget")
    def pairs(items):
        result={}
        for key,item in items:
            if key in result:raise ValueError("Duplicate JSON key")
            result[key]=item
        return result
    def constant(value):raise ValueError("Nonfinite JSON value")
    def number(value):
        result=float(value)
        if not math.isfinite(result):raise ValueError("Nonfinite JSON value")
        return result
    parsed=json.loads(value,object_pairs_hook=pairs,parse_constant=constant,parse_float=number)
    # Encoding every decoded string also checks JSON-escaped surrogates.
    json.dumps(parsed,ensure_ascii=False,allow_nan=False).encode("utf-8")
    return parsed

def _json(v):
    try:_strict_json(v);return True
    except (ValueError,RecursionError):return False
def _date(v):
    if not isinstance(v,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',v):return False
    try:date.fromisoformat(v);return True
    except ValueError:return False
def _url(v):
    if not isinstance(v,str) or any(c.isspace() or ord(c)<32 for c in v) or '\\' in v:return False
    try:
        u=urlsplit(v)
        return u.scheme in ('http','https') and bool(u.hostname) and u.username is None and u.password is None and (u.port is None or 1<=u.port<=65535)
    except ValueError:return False
def _digits(v):return (type(v) is int and v>=0 or isinstance(v,str)) and bool(re.fullmatch(r'[0-9]+',str(v)))
def _number(v):
    if type(v) not in (int,float):return None
    try:
        d=Decimal(str(v))
        return d if d.is_finite() else None
    except InvalidOperation:return None
def _measure(v):
    return len(v) if isinstance(v,(str,list,dict)) else _number(v)
def _positive(p):
    if not re.fullmatch(r'[0-9]{1,8}',p):raise ValueError('Invalid size')
    return int(p)
def _bounds(p):
    a,b=map(_positive,p.split(','))
    if a>b:raise ValueError('Invalid bounds')
    return a,b
def _step(p):
    try:d=Decimal(p)
    except InvalidOperation:raise ValueError('Invalid divisor') from None
    if not d.is_finite() or d<=0:raise ValueError('Invalid divisor')
    return d
def _choices(p):
    values=p.split(',')
    if not all(values):raise ValueError('Empty choice')
    return values

def _timezone(value):
    if not isinstance(value,str) or not 1<=len(value)<=128 or not re.fullmatch(r"[A-Za-z0-9_+.-]+(?:/[A-Za-z0-9_+.-]+)*",value):
        return False
    if any(part in (".","..") for part in value.split("/")):return False
    try:ZoneInfo(value);return True
    except (ZoneInfoNotFoundError,ValueError):return False

def _uuid_version(value,version):
    if not _uuid(value):return False
    identifier=uuid.UUID(value)
    return identifier.version==int(version) and identifier.variant==uuid.RFC_4122

def _aware_datetime(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})",value):
        return False
    if value[-1]!="Z" and (int(value[-5:-3])>23 or int(value[-2:])>59):return False
    try:return datetime.fromisoformat(value.replace("Z","+00:00")).utcoffset() is not None
    except ValueError:return False

def _cidr(value):
    if not isinstance(value,str) or len(value)>128 or "/" not in value or "%" in value:return False
    address,prefix=value.rsplit("/",1)
    if not re.fullmatch(r"[0-9]{1,3}",prefix):return False
    try:ipaddress.ip_network(value,strict=True);return True
    except ValueError:return False

def _decimal_places(value,parameter):
    if not isinstance(value,str) or len(value)>256:return False
    lower,upper=_bounds(parameter)
    match=re.fullmatch(r'[+-]?[0-9]+(?:\.([0-9]+))?',value)
    if match is None:return False
    return lower<=len(match.group(1) or '')<=upper

def _json_object(value):
    try:return isinstance(_strict_json(value),dict)
    except (ValueError,RecursionError):return False

def _json_array(value):
    try:return isinstance(_strict_json(value),list)
    except (ValueError,RecursionError):return False

def _canonical_base64(value):
    import base64,binascii
    if not isinstance(value,str) or not 1<=len(value)<=1048576:return False
    try:return base64.b64encode(base64.b64decode(value,validate=True)).decode("ascii")==value
    except (ValueError,binascii.Error):return False

def _canonical_base64url(value):
    import base64,binascii
    if not isinstance(value,str) or not 1<=len(value)<=1048576 or not re.fullmatch(r"[A-Za-z0-9_-]+",value):return False
    try:return base64.urlsafe_b64encode(base64.urlsafe_b64decode(value+"="*(-len(value)%4))).decode("ascii").rstrip("=")==value
    except (ValueError,binascii.Error):return False

def _https_origin(value):
    if not isinstance(value,str) or not 1<=len(value)<=2048 or not value.isascii() or any(ord(c)<33 or ord(c)==127 for c in value) or any(c in value for c in ("?", "#", "\\", "%")):return False
    try:
        u=urlsplit(value)
        return u.scheme=="https" and bool(u.hostname) and u.username is None and u.password is None and not u.path and not u.netloc.endswith(":") and (u.port is None or 1<=u.port<=65535)
    except ValueError:return False


def _valid_week_date(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{4}-W[0-9]{2}-[1-7]",value):
        return False
    try:
        date.fromisocalendar(int(value[:4]),int(value[6:8]),int(value[-1]))
        return True
    except ValueError:
        return False

def _valid_iso_time(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?",value):
        return False
    from datetime import time
    try:
        time.fromisoformat(value)
        return True
    except ValueError:
        return False

def _valid_semver(value):
    if not isinstance(value,str) or len(value)>256:
        return False
    match=re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?",value)
    return bool(match) and all(not (part.isdigit() and len(part)>1 and part.startswith("0")) for part in (match.group(4) or "").split("."))

def _valid_iban_checksum(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}",value):
        return False
    # Syntax and checksum only; country-specific account validation is separate.
    if not 2<=int(value[2:4])<=98:
        return False
    remainder=0
    for char in value[4:]+value[:4]:
        digits=char if char.isdigit() else str(ord(char)-55)
        for digit in digits:
            remainder=(remainder*10+int(digit))%97
    return remainder==1

def _valid_luhn(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{2,64}",value):
        return False
    total=0
    for index,char in enumerate(reversed(value)):
        number=int(char)*(2 if index%2 else 1)
        total+=number-9 if number>9 else number
    return total%10==0

def _valid_isbn13(value):
    return isinstance(value,str) and bool(re.fullmatch(r"97[89][0-9]{10}",value)) and sum(int(char)*(1 if index%2==0 else 3) for index,char in enumerate(value))%10==0


def _ipv6_unscoped(value):
    return isinstance(value, str) and "%" not in value and _ip(value) == 6


def _http_header_value(value):
    # Reject line breaks, control characters, and non-Latin-1 code points.
    return isinstance(value, str) and len(value) <= 8192 and all(
        char == "\t" or 32 <= ord(char) <= 126 or 128 <= ord(char) <= 255
        for char in value
    )


def _hostname_syntax(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 253 or not value.isascii():
        return False
    labels = value.removesuffix(".").split(".")
    return all(re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
               is not None for label in labels)


def _json_pointer(value):
    return isinstance(value, str) and len(value) <= 4096 and (
        value == "" or (value.startswith("/") and re.search(r"~(?![01])", value) is None)
    )


def _utf8_byte_length(value, bound):
    return isinstance(value, str) and len(value) <= bound and len(value.encode("utf-8")) <= bound


def _canonical_integer_text(value):
    return isinstance(value, str) and len(value) <= 256 and re.fullmatch(
        r"(?:0|-?[1-9][0-9]*)", value
    ) is not None



def _min_utf8_bytes(value, bound):
    if not isinstance(value, str) or len(value) > 1048576:
        return False
    return len(value.encode("utf-8")) >= bound


def _exact_utf8_bytes(value, bound):
    return isinstance(value, str) and len(value) <= bound and len(value.encode("utf-8")) == bound


RULES={
    'min_utf8_bytes': (True, lambda v,d,p: _min_utf8_bytes(v,_positive(p))),
    'exact_utf8_bytes': (True, lambda v,d,p: _exact_utf8_bytes(v,_positive(p))),
    'ipv6_unscoped': (False, lambda v,d,p: _ipv6_unscoped(v)),
    'http_header_value': (False, lambda v,d,p: _http_header_value(v)),
    'hostname_syntax': (False, lambda v,d,p: _hostname_syntax(v)),
    'json_pointer': (False, lambda v,d,p: _json_pointer(v)),
    'max_utf8_bytes': (True, lambda v,d,p: _utf8_byte_length(v,_positive(p))),
    'canonical_integer_text': (False, lambda v,d,p: _canonical_integer_text(v)),

    'nonempty_list': (False, lambda v,d,p: isinstance(v, list) and bool(v)),
    'nonblank_string': (False, lambda v,d,p: isinstance(v, str) and bool(v.strip())),
    'no_whitespace': (False, lambda v,d,p: isinstance(v, str) and bool(v) and not any(c.isspace() for c in v)),
    'single_line': (False, lambda v,d,p: isinstance(v, str) and not any(c in v for c in '\r\n\v\f\x1c\x1d\x1e\x85\u2028\u2029')),
    'even_integer': (False, lambda v,d,p: type(v) is int and v % 2 == 0),
    'odd_integer': (False, lambda v,d,p: type(v) is int and v % 2 == 1),
    'http_status_code': (False, lambda v,d,p: type(v) is int and 100 <= v <= 599),
    'http_media_type': (False, lambda v,d,p: isinstance(v, str) and bool(re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]{1,127}/[A-Za-z0-9!#$&^_.+-]{1,127}", v))),
    'ipv4_cidr': (False, lambda v,d,p: _cidr(v) and ipaddress.ip_network(v, strict=True).version == 4),
    'ipv6_cidr': (False, lambda v,d,p: _cidr(v) and ipaddress.ip_network(v, strict=True).version == 6),
    'ascii_printable': (False, lambda v,d,p: isinstance(v,str) and bool(v) and all(32<=ord(c)<=126 for c in v)),
    'http_header_name': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]{1,128}",v))),
    'iso_week_date': (False, lambda v,d,p: _valid_week_date(v)),
    'iso_time': (False, lambda v,d,p: _valid_iso_time(v)),
    'semver_syntax': (False, lambda v,d,p: _valid_semver(v)),
    'iban_checksum': (False, lambda v,d,p: _valid_iban_checksum(v)),
    'luhn_checksum': (False, lambda v,d,p: _valid_luhn(v)),
    'isbn13_checksum': (False, lambda v,d,p: _valid_isbn13(v)),
    'latitude': (False, lambda v,d,p: _number(v) is not None and -90<=_number(v)<=90),
    'longitude': (False, lambda v,d,p: _number(v) is not None and -180<=_number(v)<=180),
    'base64_canonical': (False, lambda v,d,p: _canonical_base64(v)),
    'base64url_canonical': (False, lambda v,d,p: _canonical_base64url(v)),
    'https_origin': (False, lambda v,d,p: _https_origin(v)),
    'integer_strict': (False, lambda v,d,p: type(v) is int),
    'finite_float': (False, lambda v,d,p: type(v) is float and math.isfinite(v)),
    'sha1_hex': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[A-Fa-f0-9]{40}',v))),
    'sha384_hex': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[A-Fa-f0-9]{96}',v))),
    'http_method_token': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Z-]{1,32}",v))),
    'utf8_text': (False, lambda v,d,p: isinstance(v,str) and len(v)<=1048576 and len(v.encode("utf-8"))<=1048576),
    'nonempty_object': (False, lambda v,d,p: isinstance(v,dict) and bool(v)),

    'sha512_hex': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[A-Fa-f0-9]{128}',v))),
    'ascii_identifier': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',v))),
    'country_code_syntax': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[A-Z]{2}',v))),
    'currency_code_syntax': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[A-Z]{3}',v))),
    'e164_syntax': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'\+[1-9][0-9]{1,14}',v))),
    'port': (False, lambda v,d,p: type(v) is int and 1<=v<=65535),
    'mac_address': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}',v))),
    'sha256_hex': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[A-Fa-f0-9]{64}',v))),
    'base64url_unpadded': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[A-Za-z0-9_-]+',v)) and len(v)%4!=1),
    'dns_label': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?',v))),
    'nonnegative': (False, lambda v,d,p: _number(v) is not None and _number(v)>=0),
    'positive': (False, lambda v,d,p: _number(v) is not None and _number(v)>0),
    'negative': (False, lambda v,d,p: _number(v) is not None and _number(v)<0),
    'hexadecimal': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[0-9a-fA-F]+',v))),
    'slug_ascii': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',v))),
    'boolean_strict': (False, lambda v,d,p: type(v) is bool),
    'alpha_ascii': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[A-Za-z]+',v))),
    'alpha_num_ascii': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[A-Za-z0-9]+',v))),
    'json_array': (False, lambda v,d,p: _json_array(v)),
    'json_object': (False, lambda v,d,p: _json_object(v)),
    'decimal_places': (True, lambda v,d,p: _decimal_places(v,p)),
    'cidr': (False, lambda v,d,p: _cidr(v)),
    'datetime_tz': (False, lambda v,d,p: _aware_datetime(v)),
    'uuid_version': (True, lambda v,d,p: _uuid_version(v,p)),
    'timezone': (False, lambda v,d,p: _timezone(v)),
    'accepted': (False, lambda v,d,p: v in ('yes','on','1','true') if isinstance(v,str) else v is True or type(v) is int and v==1),
    'declined': (False, lambda v,d,p: v in ('no','off','0','false') if isinstance(v,str) else v is False or type(v) is int and v==0),
    'ascii': (False, lambda v,d,p: isinstance(v,str) and v.isascii()),
    'alpha': (False, lambda v,d,p: isinstance(v,str) and v.isalpha()),
    'alpha_num': (False, lambda v,d,p: isinstance(v,str) and v.isalnum()),
    'alpha_dash': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[A-Za-z0-9_-]+',v))),
    'lowercase': (False, lambda v,d,p: isinstance(v,str) and v==v.lower()),
    'uppercase': (False, lambda v,d,p: isinstance(v,str) and v==v.upper()),
    'hex_color': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})',v))),
    'uuid': (False, lambda v,d,p: _uuid(v)),
    'ulid': (False, lambda v,d,p: isinstance(v,str) and bool(re.fullmatch(r'[0-7][0-9A-HJKMNP-TV-Z]{25}',v,re.I|re.ASCII))),
    'ip': (False, lambda v,d,p: _ip(v) is not None),
    'ipv4': (False, lambda v,d,p: _ip(v)==4),
    'ipv6': (False, lambda v,d,p: _ip(v)==6),
    'json': (False, lambda v,d,p: _json(v)),
    'date': (False, lambda v,d,p: _date(v)),
    'url': (False, lambda v,d,p: _url(v)),
    'required_array_keys': (True, lambda v,d,p: isinstance(v,dict) and set(_choices(p))<=v.keys()),
    'allowed_array_keys': (True, lambda v,d,p: isinstance(v,dict) and v.keys()<=set(_choices(p))),
    'exact_array_keys': (True, lambda v,d,p: isinstance(v,dict) and v.keys()==set(_choices(p))),
    'contains': (True, lambda v,d,p: isinstance(v,list) and all(item in v for item in _choices(p))),
    'doesnt_contain': (True, lambda v,d,p: isinstance(v,list) and all(item not in v for item in _choices(p))),
    'list': (False, lambda v,d,p: isinstance(v,list)),
    'distinct': (False, lambda v,d,p: isinstance(v,list) and all(x not in v[:i] for i,x in enumerate(v))),
    'distinct_strict': (False, lambda v,d,p: isinstance(v,list) and all(not any(type(x) is type(y) and x==y for y in v[:i]) for i,x in enumerate(v))),
    'missing_with': (True, lambda v,d,p: not any(k in d for k in _choices(p))),
    'prohibits': (True, lambda v,d,p: v is None or v=="" or v==[] or v=={} or all(k not in d or d[k] is None or d[k]=="" or d[k]==[] or d[k]=={} for k in _choices(p))),
    'filled': (False, lambda v,d,p: v is not None and (not isinstance(v,(str,list,dict)) or bool(v.strip() if isinstance(v,str) else v))),
    'starts_with': (True, lambda v,d,p: isinstance(v,str) and v.startswith(tuple(_choices(p)))),
    'ends_with': (True, lambda v,d,p: isinstance(v,str) and v.endswith(tuple(_choices(p)))),
    'doesnt_start_with': (True, lambda v,d,p: isinstance(v,str) and not v.startswith(tuple(_choices(p)))),
    'doesnt_end_with': (True, lambda v,d,p: isinstance(v,str) and not v.endswith(tuple(_choices(p)))),
    'not_in': (True, lambda v,d,p: isinstance(v,str) and v not in _choices(p)),
    'different': (True, lambda v,d,p: p in d and (type(v) is not type(d[p]) or v!=d[p])),
    'confirmed': (True, lambda v,d,p: p in d and type(v) is type(d[p]) and v==d[p]),
    'digits': (True, lambda v,d,p: _digits(v) and len(str(v))==_positive(p)),
    'min_digits': (True, lambda v,d,p: _digits(v) and len(str(v))>=_positive(p)),
    'max_digits': (True, lambda v,d,p: _digits(v) and len(str(v))<=_positive(p)),
    'digits_between': (True, lambda v,d,p: _digits(v) and _bounds(p)[0]<=len(str(v))<=_bounds(p)[1]),
    'size': (True, lambda v,d,p: _measure(v)==_positive(p)),
    'between': (True, lambda v,d,p: _measure(v) is not None and _bounds(p)[0]<=_measure(v)<=_bounds(p)[1]),
    'multiple_of': (True, lambda v,d,p: _number(v) is not None and _number(v)%_step(p)==0),
    'gt': (True, lambda v,d,p: _number(v) is not None and _number(d.get(p)) is not None and _number(v)>_number(d[p])),
    'gte': (True, lambda v,d,p: _number(v) is not None and _number(d.get(p)) is not None and _number(v)>=_number(d[p])),
    'lt': (True, lambda v,d,p: _number(v) is not None and _number(d.get(p)) is not None and _number(v)<_number(d[p])),
    'lte': (True, lambda v,d,p: _number(v) is not None and _number(d.get(p)) is not None and _number(v)<=_number(d[p])),
    'before': (True, lambda v,d,p: _date(v) and _date(p) and v<p),
    'after': (True, lambda v,d,p: _date(v) and _date(p) and v>p),
    'before_or_equal': (True, lambda v,d,p: _date(v) and v<=p),
    'after_or_equal': (True, lambda v,d,p: _date(v) and v>=p),
    'date_equals': (True, lambda v,d,p: _date(v) and v==p),
    'before_field': (True, lambda v,d,p: _date(v) and _date(d.get(p)) and v<d[p]),
    'after_field': (True, lambda v,d,p: _date(v) and _date(d.get(p)) and v>d[p]),
    'after_or_equal_field': (True, lambda v,d,p: _date(v) and _date(d.get(p)) and v>=d[p]),
    'before_or_equal_field': (True, lambda v,d,p: _date(v) and _date(d.get(p)) and v<=d[p]),
}

def compile_extra(spec):
    name,sep,param=spec.partition(':')
    if name not in RULES:return None
    takes_parameter,check=RULES[name]
    if takes_parameter!=bool(sep) or (sep and not param):raise ValueError('Invalid validation rule: '+name)
    if name in ('starts_with','ends_with','doesnt_start_with','doesnt_end_with','not_in','missing_with','prohibits','required_array_keys','allowed_array_keys','contains','doesnt_contain','exact_array_keys'):_choices(param)
    if name in ('digits','min_digits','max_digits','size','max_utf8_bytes','min_utf8_bytes','exact_utf8_bytes'):_positive(param)
    if name in ('digits_between','between','decimal_places'):_bounds(param)
    if name=='multiple_of':_step(param)
    if name=='uuid_version' and param not in ('1','3','4','5','6','7','8'):raise ValueError('Invalid UUID version')
    if name in ('before','after','before_or_equal','after_or_equal','date_equals') and not _date(param):raise ValueError('Invalid date bound')
    from .validation import Rule
    def validate(value,data):
        try:return bool(check(value,data,param))
        except (ArithmeticError,ValueError,TypeError):return False
    return Rule(validate,'Must satisfy '+name+'.')
