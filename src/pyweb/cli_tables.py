"""Readable console tables without changing machine-readable command output."""
import json
import re
import shutil
import sys
import textwrap
from .cli_presentation import color_enabled, paint

def clean_cell(value):
    return re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", str(value))

def render_table(headers, rows, *, width=100):
    headers=tuple(map(clean_cell,headers))
    rows=[tuple(map(clean_cell,row)) for row in rows]
    if not headers or any(len(row)!=len(headers) for row in rows):
        raise ValueError("Invalid table column count")
    sizes=[max(len(header),*(len(row[i]) for row in rows),1) for i,header in enumerate(headers)]
    available=max(len(headers)*8+3*(len(headers)-1),width)
    while sum(sizes)+3*(len(headers)-1)>available:
        i=max(range(len(sizes)),key=lambda index:sizes[index])
        sizes[i]-=1
    def format_row(row):
        chunks=[textwrap.wrap(value,size,break_long_words=True,break_on_hyphens=False) or [""] for value,size in zip(row,sizes)]
        return ["   ".join((parts[index] if index<len(parts) else "").ljust(size) for parts,size in zip(chunks,sizes)).rstrip() for index in range(max(map(len,chunks)))]
    return "\n".join([*format_row(headers),"   ".join("─"*size for size in sizes),*(line for row in rows for line in format_row(row))])

def show_records(title,headers,records,*,as_json=False,color_mode=None,stream=None):
    stream=stream if stream is not None else sys.stdout
    records=list(records)
    if as_json:
        print(json.dumps(records,ensure_ascii=False),file=stream)
        return
    color=color_enabled(stream,color_mode)
    print(paint(title,"1;32",color),file=stream)
    print(file=stream)
    if records:
        print(render_table(headers,[tuple(record[key] for key in headers) for record in records],width=shutil.get_terminal_size((100,24)).columns),file=stream)
    else:
        print("No records found.",file=stream)
    print(file=stream)
    print(f"Total: {len(records)}",file=stream)

def route_records(rows,*,method=None,path=None):
    return [{"Method":methods,"URI":uri,"Name":name or ""} for methods,uri,name in rows if (not method or method.upper() in [m.strip().upper() for m in methods.split(",")]) and (not path or path in uri)]

def migration_records(rows,*,pending=False):
    return [{"Migration":name,"Status":"Applied" if done else "Pending"} for name,done in rows if not pending or not done]

def record_columns(headers):
    if not isinstance(headers,(tuple,list)) or not 1<=len(headers)<=100 or any(not isinstance(h,str) or not h or len(h)>200 or clean_cell(h)!=h for h in headers) or len(set(headers))!=len(headers): raise ValueError("Invalid columns")
    return tuple(headers)

def record_projection(records,headers,*,maximum=1000):
    from itertools import islice
    from collections.abc import Mapping
    headers=record_columns(headers)
    if type(maximum) is not int or not 1<=maximum<=100000: raise ValueError("Invalid record budget")
    rows=tuple(islice(records,maximum+1))
    if len(rows)>maximum or any(not isinstance(r,Mapping) or not set(headers)<=r.keys() for r in rows): raise ValueError("Invalid record inventory")
    return [{k:r[k] for k in headers} for r in rows]

def record_filter(records,filters,*,maximum=1000):
    from itertools import islice
    from collections.abc import Mapping
    if not isinstance(filters,dict) or len(filters)>100 or type(maximum) is not int or not 1<=maximum<=100000: raise ValueError("Invalid filters")
    rows=tuple(islice(records,maximum+1))
    if len(rows)>maximum or any(not isinstance(r,Mapping) for r in rows): raise ValueError("Invalid inventory")
    return [dict(r) for r in rows if all(k in r and r[k]==v for k,v in filters.items())]

def record_sort(records,headers,*,key,reverse=False,maximum=1000):
    headers=record_columns(headers)
    if key not in headers or type(reverse) is not bool: raise ValueError("Invalid sort")
    rows=record_projection(records,headers,maximum=maximum)
    return sorted(rows,key=lambda r:(r[key] is None,r[key]),reverse=reverse)

def record_page(records,headers,*,offset=0,limit=20,maximum=1000):
    if type(offset) is not int or offset<0 or type(limit) is not int or not 1<=limit<=1000: raise ValueError("Invalid page")
    rows=record_projection(records,headers,maximum=maximum)
    return {"records":rows[offset:offset+limit],"total":len(rows),"next_offset":offset+limit if offset+limit<len(rows) else None}

def record_json(records,headers,*,maximum=1000):
    return json.dumps(record_projection(records,headers,maximum=maximum),ensure_ascii=False,allow_nan=False,separators=(",",":"))

def record_csv_cell(value):
    if value is None: return ""
    if isinstance(value,str):
        if value.lstrip(" \t\r\n").startswith(("=","+","-","@")) or value.startswith(("\t","\r","\n")): return "'"+value
        return value
    return value

def record_csv(records,headers,*,maximum=1000):
    import csv,io
    headers=record_columns(headers);rows=record_projection(records,headers,maximum=maximum)
    stream=io.StringIO(newline="");writer=csv.writer(stream)
    writer.writerow([record_csv_cell(v) for v in headers])
    for row in rows: writer.writerow([record_csv_cell(row[k]) for k in headers])
    return stream.getvalue()

def record_rename(records,headers,aliases,*,maximum=1000):
    headers=record_columns(headers)
    if not isinstance(aliases,dict) or not aliases.keys()<=set(headers): raise ValueError("Invalid aliases")
    names=record_columns([aliases.get(k,k) for k in headers])
    return [dict(zip(names,row.values())) for row in record_projection(records,headers,maximum=maximum)]

def record_export(records,headers,*,format='json',maximum=1000):
    if format not in ("json","csv"): raise ValueError("Unsupported export format")
    return (record_json if format=="json" else record_csv)(records,headers,maximum=maximum)
