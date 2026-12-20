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
