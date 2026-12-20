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
