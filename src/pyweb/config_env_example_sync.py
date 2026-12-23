import os
import re
import tempfile
import hashlib
from pathlib import Path

def env_key(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Z_][A-Z0-9_]{0,127}",value):raise ValueError("Invalid environment key")
    return value

def placeholder(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_./:@+-]{0,256}",value):raise ValueError("Invalid example placeholder")
    return value

def example_schema(keys):
    if not isinstance(keys,dict) or len(keys)>1000:raise ValueError("Invalid schema")
    return {env_key(k):placeholder(v) for k,v in keys.items()}

def parse_example(text):
    if not isinstance(text,str) or len(text.encode())>1048576:raise ValueError("Invalid example file")
    result={}
    for row in text.splitlines():
        if not row.strip() or row.lstrip().startswith("#"):continue
        key,sep,value=row.partition("=")
        if not sep or key in result:raise ValueError("Invalid or duplicate example key")
        result[env_key(key)]=placeholder(value)
    return result

def example_difference(current,schema):
    current=example_schema(current);schema=example_schema(schema)
    return {"missing":tuple(k for k in schema if k not in current),"extra":tuple(k for k in current if k not in schema),"changed":tuple(k for k in schema if k in current and schema[k]!=current[k])}

def render_example(schema):
    return "# Generated example configuration; use a private .env for real values.\n"+"".join(f"{k}={v}\n" for k,v in sorted(example_schema(schema).items()))

def example_digest(raw):
    if not isinstance(raw,bytes):raise TypeError("Expected bytes")
    return hashlib.sha256(raw).hexdigest()

def read_example(root):
    path=Path(root).resolve(strict=True)/".env.example"
    if path.is_symlink():raise ValueError("Symbolic example file")
    try:
        with path.open("rb") as f:raw=f.read(1048577)
    except FileNotFoundError:return {},None
    if len(raw)>1048576:raise ValueError("Example exceeds budget")
    return parse_example(raw.decode()),example_digest(raw)

def plan_example(root,schema):
    current,digest=read_example(root)
    return {**example_difference(current,schema),"expected_digest":digest,"text":render_example(schema)}

def apply_example(root,schema,*,expected_digest):
    root=Path(root).resolve(strict=True)
    _,actual=read_example(root)
    if actual!=expected_digest:raise RuntimeError("Example changed since review")
    data=render_example(schema).encode()
    fd,temp=tempfile.mkstemp(dir=root)
    try:
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(temp,root/".env.example")
    finally:
        if os.path.exists(temp):os.unlink(temp)
    return example_digest(data)
