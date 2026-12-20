from string import Template
def render_template(source,values,*,max_bytes=1048576):
    if not isinstance(source,str) or type(max_bytes) is not int or not 1<=max_bytes<=16777216:raise ValueError("Invalid template budget")
    template=Template(source)
    if not template.is_valid():raise ValueError("Invalid template syntax")
    names=set(template.get_identifiers())
    if names!=set(values) or any(not isinstance(value,str) for value in values.values()):raise ValueError("Template variables mismatch")
    rendered=template.substitute(values)
    if len(rendered.encode("utf-8"))>max_bytes:raise ValueError("Rendered template exceeds budget")
    return rendered

def template_variables(source,*,max_bytes=1048576):
    if not isinstance(source,str) or type(max_bytes) is not int or not 1<=max_bytes<=16777216 or len(source.encode())>max_bytes:raise ValueError("Invalid template")
    template=Template(source)
    if not template.is_valid():raise ValueError("Invalid template syntax")
    return tuple(sorted(set(template.get_identifiers())))

def validate_values(values):
    import re
    if not isinstance(values,dict) or len(values)>1000 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",k) or not isinstance(v,str) or len(v.encode())>1048576 for k,v in values.items()):raise ValueError("Invalid template values")
    return dict(values)

def validate_template_paths(paths):
    import re
    if not isinstance(paths,(tuple,list)) or not 1<=len(paths)<=1000 or len(set(paths))!=len(paths) or any(not isinstance(p,str) or len(p)>512 or not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*",p) or any(s in (".","..") for s in p.split("/")) for p in paths):raise ValueError("Invalid template paths")
    return tuple(sorted(paths))

def variable_inventory(sources):
    if not isinstance(sources,dict):raise ValueError("Expected template mapping")
    return {p:template_variables(sources[p]) for p in validate_template_paths(list(sources))}

def variable_report(sources,values):
    inventory=variable_inventory(sources);values=validate_values(values)
    expected={n for names in inventory.values() for n in names}
    return {"missing":tuple(sorted(expected-values.keys())),"unused":tuple(sorted(values.keys()-expected)),"files":inventory}

def prepare_render(sources,values,*,max_bytes=1048576,max_total=4194304):
    if type(max_total) is not int or not 1<=max_total<=16777216:raise ValueError("Invalid batch budget")
    report=variable_report(sources,values)
    if report["missing"] or report["unused"]:raise ValueError("Template variables mismatch")
    rendered={};total=0
    for p,names in report["files"].items():
        value=render_template(sources[p],{n:values[n] for n in names},max_bytes=max_bytes)
        total+=len(value.encode())
        if total>max_total:raise ValueError("Template batch exceeds budget")
        rendered[p]=value
    return rendered

def render_digest(rendered):
    import hashlib
    if not isinstance(rendered,dict):raise ValueError("Expected rendered mapping")
    return {p:hashlib.sha256(rendered[p].encode()).hexdigest() for p in validate_template_paths(list(rendered))}

def render_report(sources,values,**limits):
    rows=prepare_render(sources,values,**limits)
    return {"count":len(rows),"bytes":sum(len(v.encode()) for v in rows.values()),"digests":render_digest(rows)}

def template_changes(previous,current):
    a,b=map(variable_inventory,(previous,current))
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"variables_changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def require_render_digest(sources,values,expected,**limits):
    rows=prepare_render(sources,values,**limits)
    if render_digest(rows)!=expected:raise ValueError("Rendered template digest mismatch")
    return rows
