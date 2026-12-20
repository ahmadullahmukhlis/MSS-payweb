"""Optional trusted local Node renderer; no network SSR endpoint."""
import json
from pathlib import Path
import shutil
import subprocess
from markupsafe import Markup


class NodeRenderer:
    def __init__(self, script, *, timeout=3):
        self.script=Path(script).resolve(strict=True)
        if not self.script.is_file() or self.script.suffix not in ('.mjs','.cjs','.js') or type(timeout) is not int or not 1<=timeout<=10:
            raise ValueError('Invalid SSR renderer configuration')
        self.node=shutil.which('node')
        if not self.node:raise ValueError('Node.js is required for SSR')
        self.timeout=timeout

    def __call__(self,page):
        data=json.dumps(page,ensure_ascii=True,allow_nan=False).encode()
        if len(data)>1048576:raise ValueError('SSR input too large')
        result=subprocess.run([self.node,str(self.script)],input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              cwd=self.script.parent,timeout=self.timeout,check=True)
        if len(result.stdout)>1048576:raise ValueError('SSR output too large')
        return Markup(result.stdout.decode('utf-8'))

def validate_limits(max_input_bytes,max_output_bytes):
    if any(type(v) is not int or not 1<=v<=1048576 for v in (max_input_bytes,max_output_bytes)):raise ValueError("Invalid SSR budget")
    return max_input_bytes,max_output_bytes

def encode_page(page,*,max_bytes=1048576):
    import re
    from .inertia import local_url,key
    validate_limits(max_bytes,1)
    if not isinstance(page,dict) or not isinstance(page.get("component"),str) or len(page["component"])>200 or not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",page["component"]) or not isinstance(page.get("props"),dict) or any(not key(k) for k in page["props"]) or not isinstance(page.get("version"),str):raise ValueError("Invalid SSR page")
    local_url(page.get("url"))
    raw=json.dumps(page,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode()
    if len(raw)>max_bytes:raise ValueError("SSR input too large")
    return raw

def validate_markup(value,*,max_bytes=1048576):
    validate_limits(1,max_bytes)
    if not isinstance(value,Markup) or len(value.encode())>max_bytes:raise ValueError("Invalid trusted SSR output")
    return value

def render_checked(renderer,page,*,max_input_bytes=1048576,max_output_bytes=1048576):
    import inspect
    validate_limits(max_input_bytes,max_output_bytes)
    if not callable(renderer):raise TypeError("Renderer required")
    raw=encode_page(page,max_bytes=max_input_bytes)
    value=renderer(json.loads(raw))
    if inspect.iscoroutine(value):value.close();raise TypeError("SSR renderer must be synchronous")
    return validate_markup(value,max_bytes=max_output_bytes)

class BoundedRenderer:
    def __init__(self,renderer,*,max_input_bytes=1048576,max_output_bytes=1048576):
        validate_limits(max_input_bytes,max_output_bytes)
        if not callable(renderer):raise TypeError("Renderer required")
        self.renderer=renderer;self.limits={"max_input_bytes":max_input_bytes,"max_output_bytes":max_output_bytes}
    def __call__(self,page):
        return render_checked(self.renderer,page,**self.limits)

def render_report(renderer,page,**limits):
    from time import monotonic
    raw=encode_page(page,max_bytes=limits.get("max_input_bytes",1048576));start=monotonic()
    result=render_checked(renderer,page,**limits)
    return {"component":page["component"],"input_bytes":len(raw),"output_bytes":len(result.encode()),"seconds":monotonic()-start}

def prepare_pages(pages,*,max_pages=20,max_total=4194304):
    from itertools import islice
    if type(max_pages) is not int or not 1<=max_pages<=100 or type(max_total) is not int or not 1<=max_total<=16777216:raise ValueError("Invalid SSR batch")
    rows=[];total=0
    for page in islice(pages,max_pages+1):
        if len(rows)>=max_pages:raise ValueError("Too many pages")
        raw=encode_page(page);total+=len(raw)
        if total>max_total:raise ValueError("SSR batch exceeds budget")
        rows.append(json.loads(raw))
    return tuple(rows)

def render_suite(renderer,pages,*,max_pages=20,max_total=4194304,**limits):
    validate_limits(limits.get("max_input_bytes",1048576),limits.get("max_output_bytes",1048576))
    reports=[]
    for p in prepare_pages(pages,max_pages=max_pages,max_total=max_total):
        try:report=render_report(renderer,p,**limits)
        except Exception as error:reports.append({"component":p["component"],"ready":False,"error_type":type(error).__name__})
        else:reports.append({**report,"ready":True})
    return tuple(reports)

def suite_summary(reports):
    rows=tuple(reports)
    return {"count":len(rows),"ready":bool(rows) and all(r["ready"] is True for r in rows),"failed":tuple(r["component"] for r in rows if r["ready"] is not True)}

def require_render_suite(renderer,pages,**options):
    report=suite_summary(render_suite(renderer,pages,**options))
    if not report["ready"]:raise RuntimeError("SSR release checks failed")
    return report
