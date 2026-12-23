"""Reusable console components with safe text and noninteractive confirmation."""
import sys
import shutil
import textwrap
from .cli_presentation import color_enabled, paint
from .cli_tables import clean_cell, render_table
from .prompts import Prompts, PromptUnavailable

def message(value, *, level="info", stream=None, color_mode=None):
    styles={"info":("INFO","36"),"success":("SUCCESS","32"),"warning":("WARNING","33"),"error":("ERROR","31")}
    if level not in styles:raise ValueError("Unknown message level")
    stream=(sys.stderr if level in ("warning","error") else sys.stdout) if stream is None else stream
    label,code=styles[level]
    print(paint(label,"1;"+code,color_enabled(stream,color_mode))+"  "+clean_cell(value),file=stream)

def panel(title, body, *, stream=None, color_mode=None, width=None):
    stream=sys.stdout if stream is None else stream
    width=min(100,shutil.get_terminal_size((80,24)).columns) if width is None else width
    if type(width) is not int or not 20<=width<=200:raise ValueError("Panel width must be 20 to 200")
    color=color_enabled(stream,color_mode)
    inner=width-4
    lines=textwrap.wrap(clean_cell(title),inner) or [""]
    print(paint("+"+"-"*(width-2)+"+","36",color),file=stream)
    for line in lines:print("| "+paint(line.ljust(inner),"1;36",color)+" |",file=stream)
    print("+"+"-"*(width-2)+"+",file=stream)
    for raw in str(body).splitlines() or [""]:
        for line in textwrap.wrap(clean_cell(raw),inner) or [""]:
            print("| "+line.ljust(inner)+" |",file=stream)
    print("+"+"-"*(width-2)+"+",file=stream)

def table(headers,rows,*,stream=None,width=None):
    stream=sys.stdout if stream is None else stream
    width=shutil.get_terminal_size((100,24)).columns if width is None else width
    if type(width) is not int or not 20<=width<=1000:raise ValueError("Invalid table width")
    print(render_table(headers,rows,width=width),file=stream)

def confirm(label,*,default=False,prompts=None):
    if type(default) is not bool:raise ValueError("Confirmation default must be boolean")
    prompts=Prompts() if prompts is None else prompts
    # Never approve an operation merely because stdin is redirected.
    if not prompts.interactive:return False
    try:return prompts.confirm(clean_cell(label),default=default)
    except PromptUnavailable:return False

def terminal_text(value,*,maximum=4096):
    import unicodedata
    if type(maximum) is not int or not 1<=maximum<=65536:raise ValueError('Invalid text budget')
    raw=str(value)
    if len(raw)>maximum:raw=raw[:maximum]+'…'
    return ''.join(' ' if unicodedata.category(c) in ('Cc','Cf','Cs','Zl','Zp') else c for c in raw)

def key_value_rows(values):
    if not isinstance(values,dict) or len(values)>100 or any(not isinstance(k,str) or not k for k in values):raise ValueError('Invalid key-value rows')
    return tuple((terminal_text(k),terminal_text(v)) for k,v in values.items())

def key_value_table(values,*,stream=None,width=80):
    return table(('Field','Value'),key_value_rows(values),stream=stream,width=width)

def checklist_rows(checks):
    if not isinstance(checks,dict) or len(checks)>100 or any(not isinstance(k,str) or not k or type(v) is not bool for k,v in checks.items()):raise ValueError('Invalid checks')
    return tuple((terminal_text(k),'PASS' if v else 'FAIL') for k,v in checks.items())

def checklist(checks,*,stream=None,width=80):
    rows=checklist_rows(checks);table(('Check','Status'),rows,stream=stream,width=width)
    return all(checks.values())

def checklist_require(checks,*,stream=None,width=80):
    if not checklist(checks,stream=stream,width=width):raise RuntimeError('Required checks failed')
    return True

def bullet_list(items,*,ordered=False,stream=None):
    from itertools import islice
    if isinstance(items,(str,bytes)) or type(ordered) is not bool:raise ValueError('Invalid items')
    rows=tuple(islice(items,101))
    if len(rows)>100:raise ValueError('Too many items')
    stream=sys.stdout if stream is None else stream
    for i,item in enumerate(rows,1):print((str(i)+'. ' if ordered else '- ')+terminal_text(item),file=stream)
    return len(rows)

def operation_result(name,*,success,details=None):
    if not isinstance(name,str) or not name or type(success) is not bool or details is not None and not isinstance(details,dict):raise ValueError('Invalid result')
    return {'name':terminal_text(name),'success':success,'details':dict(key_value_rows({} if details is None else details))}

def show_operation_result(result,*,stream=None,as_json=False):
    import json
    if not isinstance(result,dict) or set(result)!={'name','success','details'} or type(as_json) is not bool:raise ValueError('Invalid operation result')
    row=operation_result(**result);stream=sys.stdout if stream is None else stream
    if as_json:print(json.dumps(row,ensure_ascii=False),file=stream)
    else:
        message(row['name'],level='success' if row['success'] else 'error',stream=stream)
        if row['details']:key_value_table(row['details'],stream=stream)
    return 0 if row['success'] else 1

def run_confirmed_operation(label,operation,*,prompts=None,stream=None):
    from .orm_tools import sync_call
    if not callable(operation):raise TypeError('Operation required')
    if not confirm(terminal_text(label),default=False,prompts=prompts):return {'executed':False,'value':None}
    return {'executed':True,'value':sync_call(operation)}
