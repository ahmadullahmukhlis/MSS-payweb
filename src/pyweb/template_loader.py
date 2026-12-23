"""Load packaged source templates, retaining their directory layout."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parent / 'templates'


def template_files(group: str, kind: str | None = None) -> dict[str, str]:
    if group not in {'application', 'frontends'}:
        raise ValueError('Unknown template group')
    if kind is not None and (not kind.isascii() or not kind.replace('-', '').isalnum()):
        raise ValueError('Invalid template name')
    base = _ROOT / group
    if kind is not None:
        base = base / kind
    if not base.is_dir():
        raise ValueError('Unknown template')
    result = {}
    for source in sorted(base.rglob('*.tmpl')):
        parts = list(source.relative_to(base).parts)
        parts[-1] = parts[-1][:-5]
        parts = ['.' + p[4:] if p.startswith('dot_') else p for p in parts]
        result['/'.join(parts)] = source.read_text(encoding='utf-8')
    if not result:
        raise RuntimeError(f'Empty packaged template: {base.name}')
    return result

def validate_selection(group,kind=None):
    import re
    if group not in ("application","frontends") or (kind is not None and (not isinstance(kind,str) or not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*",kind) or len(kind)>64)):raise ValueError("Invalid template selection")
    return group,kind

def template_base(group,kind=None):
    group,kind=validate_selection(group,kind)
    root=_ROOT.resolve(strict=True);base=(root/group if kind is None else root/group/kind).resolve(strict=True)
    if not base.is_relative_to(root) or not base.is_dir():raise ValueError("Invalid template directory")
    return base

def output_path(relative):
    import re
    p=Path(relative)
    if p.is_absolute() or p.suffix!=".tmpl" or any(x in (".","..") for x in p.parts):raise ValueError("Invalid template path")
    parts=list(p.parts);parts[-1]=parts[-1][:-5]
    parts=["."+s[4:] if s.startswith("dot_") else s for s in parts]
    if any(not re.fullmatch(r"[A-Za-z0-9_.-]+",s) or s in (".","..") for s in parts):raise ValueError("Invalid output path")
    return "/".join(parts)

def checked_templates(group,kind=None,*,max_files=1000,max_file_bytes=1048576,max_total=8388608):
    if any(type(v) is not int for v in (max_files,max_file_bytes,max_total)) or not 1<=max_files<=10000 or not 1<=max_file_bytes<=16777216 or not 1<=max_total<=67108864:raise ValueError("Invalid template limits")
    base=template_base(group,kind);result={};total=0
    for p in base.rglob("*.tmpl"):
        if len(result)>=max_files:raise ValueError("Too many templates")
        name=output_path(p.relative_to(base))
        resolved=p.resolve(strict=True)
        if not resolved.is_relative_to(base) or not resolved.is_file() or name in result:raise ValueError("Invalid or duplicate template")
        with resolved.open("rb") as stream:raw=stream.read(max_file_bytes+1)
        total+=len(raw)
        if len(raw)>max_file_bytes or total>max_total:raise ValueError("Template budget exceeded")
        result[name]=raw.decode("utf-8")
    if not result:raise ValueError("Empty template collection")
    return dict(sorted(result.items()))

def template_manifest(templates):
    import hashlib
    if not isinstance(templates,dict) or not templates:raise ValueError("Expected templates")
    return {k:{"bytes":len(v.encode()),"sha256":hashlib.sha256(v.encode()).hexdigest()} for k,v in sorted(templates.items())}

def template_report(group,kind=None,**limits):
    rows=template_manifest(checked_templates(group,kind,**limits))
    return {"count":len(rows),"bytes":sum(r["bytes"] for r in rows.values()),"files":rows}

def verify_template_manifest(group,expected,kind=None,**limits):
    actual=template_manifest(checked_templates(group,kind,**limits))
    if actual!=expected:raise ValueError("Template manifest mismatch")
    return actual

def template_release_changes(previous,current):
    return {"added":tuple(sorted(current.keys()-previous.keys())),"removed":tuple(sorted(previous.keys()-current.keys())),"changed":tuple(sorted(k for k in previous.keys()&current.keys() if previous[k]!=current[k]))}

def select_templates(group,paths,kind=None,**limits):
    rows=checked_templates(group,kind,**limits)
    if not isinstance(paths,(tuple,list)) or not paths or len(set(paths))!=len(paths) or any(p not in rows for p in paths):raise ValueError("Unknown template selection")
    return {p:rows[p] for p in paths}

def require_template_files(group,paths,kind=None,**limits):
    rows=checked_templates(group,kind,**limits)
    if not isinstance(paths,(tuple,list)) or not paths or any(p not in rows for p in paths):raise ValueError("Required packaged template missing")
    return rows


def template_groups():
    return tuple(group for group in ("application","frontends") if (_ROOT/group).is_dir())

def template_kinds(group):
    base=template_base(group)
    result=[]
    for path in sorted(base.iterdir()):
        if path.is_dir() and not path.is_symlink():
            try: validate_selection(group,path.name)
            except ValueError: continue
            if any(path.rglob("*.tmpl")): result.append(path.name)
    return tuple(result)

def template_exists(group,kind=None):
    try: template_base(group,kind)
    except (ValueError,OSError): return False
    return True

def template_paths(group,kind=None,**limits):
    return tuple(checked_templates(group,kind,**limits))

def template_by_extension(group,kind=None,**limits):
    result={}
    for name in template_paths(group,kind,**limits):
        result.setdefault(Path(name).suffix.lower(),[]).append(name)
    return {key:tuple(values) for key,values in result.items()}

def template_select_prefix(group,prefix,kind=None,**limits):
    from .filesystem_paths import normalize_relative
    prefix=normalize_relative(prefix)
    return {k:v for k,v in checked_templates(group,kind,**limits).items() if k.startswith(prefix+"/")}

def template_destination_plan(group,root,kind=None,**limits):
    from .filesystem_paths import resolve_under
    templates=checked_templates(group,kind,**limits)
    root=Path(root).resolve()
    result={}
    for name,value in templates.items():
        target=resolve_under(root,name)
        raw=value.encode("utf-8")
        result[name]={"path":target,"bytes":len(raw),"exists":target.exists(),"directory":target.is_dir()}
    return result

def template_destination_conflicts(group,root,kind=None,**limits):
    plan=template_destination_plan(group,root,kind,**limits)
    result=[]
    base=Path(root).resolve()
    for name,row in plan.items():
        target=row["path"]
        if row["exists"] or any(p.exists() and not p.is_dir() for p in target.parents if p!=base and p.is_relative_to(base)):
            result.append(name)
    return tuple(result)

def template_require_empty_destinations(group,root,kind=None,**limits):
    if template_destination_conflicts(group,root,kind,**limits):
        raise ValueError("Template destination collision")
    return template_destination_plan(group,root,kind,**limits)

def template_manifest_subset(group,paths,kind=None,**limits):
    return template_manifest(select_templates(group,paths,kind,**limits))
