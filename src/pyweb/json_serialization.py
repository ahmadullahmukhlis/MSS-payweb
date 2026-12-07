from datetime import date,datetime,timezone
from decimal import Decimal
from enum import Enum
from uuid import UUID
import json,base64,hashlib
def json_default(value):
    if isinstance(value,Decimal):
        if not value.is_finite():raise ValueError("Nonfinite decimal")
        return str(value)
    if isinstance(value,(date,datetime)):return value.isoformat()
    if isinstance(value,UUID):return str(value)
    if isinstance(value,Enum):return value.value
    raise TypeError("Unsupported JSON type")
def dumps(value):return json.dumps(value,default=json_default,allow_nan=False,ensure_ascii=False,separators=(",",":"))
def _reject(value):raise ValueError("Invalid JSON constant")
def loads(value):return json.loads(value,parse_constant=_reject)
def canonical_json(value):return json.dumps(value,default=json_default,allow_nan=False,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def json_digest(value):return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()
def pretty_json(value):return json.dumps(value,default=json_default,allow_nan=False,ensure_ascii=False,indent=2)
def json_clone(value):return loads(dumps(value))
def json_equal(a,b):return canonical_json(a)==canonical_json(b)
def json_lines(values):return "".join(dumps(v)+"\n" for v in values)
def parse_lines(text):return [loads(line) for line in text.splitlines() if line.strip()]
def encode_binary(value):return base64.b64encode(value).decode("ascii")
def decode_binary(value):return base64.b64decode(value,validate=True)
