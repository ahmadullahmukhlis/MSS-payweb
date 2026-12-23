import csv
import io

def csv_rows(records, fields, *, spreadsheet_safe=True):
    fields=tuple(fields)
    if not fields or any(not isinstance(f,str) or not f for f in fields) or len(set(fields))!=len(fields): raise ValueError("Invalid fields")
    def safe(v):
        if spreadsheet_safe and isinstance(v,str) and (v.lstrip().startswith(('=','+','-','@')) or v.startswith(('\t','\r','\n'))): return "'"+v
        return v
    buffer=io.StringIO(newline='')
    writer=csv.writer(buffer)
    writer.writerow([safe(v) for v in fields])
    yield buffer.getvalue()
    buffer.seek(0); buffer.truncate(0)
    for record in records:
        writer.writerow([safe(record.get(f,'')) for f in fields])
        yield buffer.getvalue()
        buffer.seek(0); buffer.truncate(0)

def csv_text(records,fields,*,maximum_bytes=1048576,spreadsheet_safe=True):
    if type(maximum_bytes) is not int or not 1<=maximum_bytes<=10485760: raise ValueError("Invalid CSV budget")
    parts=[]; size=0
    for line in csv_rows(records,fields,spreadsheet_safe=spreadsheet_safe):
        size+=len(line.encode("utf-8"))
        if size>maximum_bytes: raise ValueError("CSV byte budget exceeded")
        parts.append(line)
    return "".join(parts)

def csv_bytes(records,fields,*,bom=False,maximum_bytes=1048576,spreadsheet_safe=True):
    if type(bom) is not bool: raise TypeError("Invalid BOM policy")
    raw=csv_text(records,fields,maximum_bytes=maximum_bytes,spreadsheet_safe=spreadsheet_safe).encode("utf-8-sig" if bom else "utf-8")
    if len(raw)>maximum_bytes: raise ValueError("CSV byte budget exceeded")
    return raw

def csv_response(records,fields,filename,**options):
    from starlette.responses import Response
    import re
    if not isinstance(filename,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}\.csv",filename): raise ValueError("Invalid CSV filename")
    return Response(csv_bytes(records,fields,**options),media_type="text/csv",headers={"Content-Disposition":f'attachment; filename="{filename}"',"X-Content-Type-Options":"nosniff"})

def csv_project(records,fields,*,strict=True):
    from collections.abc import Mapping
    fields=tuple(fields)
    if type(strict) is not bool or not fields or any(not isinstance(k,str) or not k for k in fields) or len(set(fields))!=len(fields): raise ValueError("Invalid projection")
    for record in records:
        if not isinstance(record,Mapping) or strict and any(k not in record for k in fields): raise ValueError("Missing record field")
        yield {k:record.get(k,"") for k in fields}

def csv_rename(records,aliases):
    if not isinstance(aliases,dict) or not aliases or any(not isinstance(k,str) or not k or not isinstance(v,str) or not v for k,v in aliases.items()) or len(set(aliases.values()))!=len(aliases): raise ValueError("Invalid aliases")
    for row in csv_project(records,aliases): yield {aliases[k]:v for k,v in row.items()}

def csv_transform(records,formatters):
    from .orm_tools import sync_call
    if not isinstance(formatters,dict) or any(not callable(v) for v in formatters.values()): raise ValueError("Invalid formatters")
    for record in records:
        row=dict(record)
        for key,callback in formatters.items():
            if key not in row: raise ValueError("Missing formatted field")
            row[key]=sync_call(callback,row[key])
        yield row

def csv_select(records,predicate):
    from .orm_tools import sync_call
    if not callable(predicate): raise TypeError("Expected predicate")
    for record in records:
        row=dict(record); decision=sync_call(predicate,dict(row))
        if type(decision) is not bool: raise TypeError("Expected boolean")
        if decision: yield row

def csv_bounded_records(records,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 0<=maximum<=100000: raise ValueError("Invalid record budget")
    rows=list(islice(records,maximum+1))
    if len(rows)>maximum: raise ValueError("CSV row budget exceeded")
    return rows

def csv_export_digest(records,fields,**options):
    import hashlib
    return hashlib.sha256(csv_bytes(records,fields,**options)).hexdigest()

def csv_write_atomic(path,records,fields,**options):
    import os,tempfile
    from pathlib import Path
    raw=csv_bytes(records,fields,**options); target=Path(path)
    fd,name=tempfile.mkstemp(dir=target.parent)
    try:
        with os.fdopen(fd,"wb") as output: output.write(raw); output.flush(); os.fsync(output.fileno())
        os.replace(name,target)
    finally:
        if os.path.exists(name): os.unlink(name)
    return len(raw)
