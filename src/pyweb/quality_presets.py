"""Generate explicit, non-overwriting Ruff configuration presets."""
from pathlib import Path

PRESETS = {
    "standard": ("E4", "E7", "E9", "F", "I"),
    "strict": ("E4", "E7", "E9", "F", "I", "B", "UP", "SIM"),
}

def render_preset(name, *, line_length=100, target_version="py311"):
    if name not in PRESETS or type(line_length) is not int or not 79 <= line_length <= 120:
        raise ValueError("Invalid quality preset")
    if target_version not in ("py311","py312","py313","py314"):
        raise ValueError("Unsupported Python target")
    import json
    return (f'target-version = "{target_version}"\nline-length = {line_length}\n'
            'force-exclude = true\n\n[lint]\nselect = ' + json.dumps(list(PRESETS[name])) +
            '\n\n[format]\nquote-style = "double"\nindent-style = "space"\n')

def install_preset(root, name, **options):
    root = Path(root).resolve()
    if not (root / "pyproject.toml").is_file():
        raise ValueError("Expected Python project")
    import tomllib
    with (root / "pyproject.toml").open("rb") as file:
        project = tomllib.load(file)
    if "ruff" in project.get("tool", {}) or (root / ".ruff.toml").exists():
        raise FileExistsError("Existing Ruff configuration must be reviewed")
    path = root / "ruff.toml"
    content = render_preset(name, **options)
    with path.open("x", encoding="utf-8") as file:
        file.write(content)
    return path

def preset_names():
    return tuple(sorted(PRESETS))

def preset_rules(name):
    if not isinstance(name,str) or name not in PRESETS:raise ValueError('Unknown preset')
    return tuple(PRESETS[name])

def preset_document(name,**options):
    import tomllib
    return tomllib.loads(render_preset(name,**options))

def preset_rule_changes(before,after):
    a,b=map(lambda v:set(preset_rules(v)),(before,after))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}

def preset_digest(name,**options):
    import hashlib
    return hashlib.sha256(render_preset(name,**options).encode()).hexdigest()

def preset_project_status(root):
    import tomllib
    root=Path(root).resolve();path=root/'pyproject.toml'
    if not path.is_file():raise ValueError('Expected Python project')
    with path.open('rb') as f:project=tomllib.load(f)
    return {'embedded': 'ruff' in project.get('tool',{}),'hidden':(root/'.ruff.toml').exists() or (root/'.ruff.toml').is_symlink(),'standalone':(root/'ruff.toml').exists() or (root/'ruff.toml').is_symlink()}

def preset_install_plan(root,name,**options):
    status=preset_project_status(root)
    return {'path':Path(root).resolve()/'ruff.toml','digest':preset_digest(name,**options),'available':not any(status.values()),'existing':status}

def preset_matches(root,name,**options):
    path=Path(root).resolve()/'ruff.toml'
    if path.is_symlink() or not path.is_file():return False
    expected=render_preset(name,**options).encode()
    with path.open('rb') as f:return f.read(len(expected)+1)==expected

def preset_confirmed_install(root,name,*,expected,**options):
    import hmac
    plan=preset_install_plan(root,name,**options)
    if not plan['available']:raise FileExistsError('Existing configuration')
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(plan['digest'],expected):raise ValueError('Preset changed')
    return install_preset(root,name,**options)

def preset_require_match(root,name,**options):
    if not preset_matches(root,name,**options):raise RuntimeError('Quality configuration mismatch')
    return preset_document(name,**options)
