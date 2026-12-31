"""Install one dependency-free UI library into every generated npm starter."""
from pathlib import Path
import base64
from .template_loader import template_files

def angular_public_assets(data):
    """Ensure shared public files are served at / in every build configuration."""
    if not isinstance(data, dict):
        raise ValueError("Invalid Angular configuration")
    try:
        build = data["projects"]["pyweb"]["architect"]["build"]
        options = build["options"]
    except (KeyError, TypeError) as exc:
        raise ValueError("Missing Angular build configuration") from exc
    configurations = build.get("configurations", {})
    if not isinstance(options, dict) or not isinstance(configurations, dict):
        raise ValueError("Invalid Angular build options")
    if any(not isinstance(v, dict) for v in configurations.values()):
        raise ValueError("Invalid Angular build configuration entry")
    selected = (options, *(v for v in configurations.values() if "assets" in v))
    if any(not isinstance(settings.get("assets", []), list) for settings in selected):
        raise ValueError("Invalid Angular assets configuration")
    changed = False
    for settings in selected:
        assets = settings.setdefault("assets", [])
        if not any(isinstance(row, dict) and row.get("glob") == "**/*"
                   and isinstance(row.get("input"), str)
                   and row["input"].rstrip("/") == "public"
                   and isinstance(row.get("output", ""), str)
                   and row.get("output", "").strip("/") == ""
                   and not row.get("ignore") for row in assets):
            assets.append({"glob": "**/*", "input": "public", "output": "/"})
            changed = True
    return changed

def install_shared_ui(target, kind):
    target = Path(target).resolve()
    files = template_files('frontends', 'shared-ui')
    public = target / 'public'
    if not public.resolve().is_relative_to(target):
        raise ValueError('Public directory escapes frontend')
    logo_data = files.pop('mss-reference-logo.b64')
    logo = base64.b64decode(''.join(logo_data.split()), validate=True)
    if not logo.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('Invalid MSS logo')
    for name in (*files, 'mss-logo.png'):
        if not (public / name).resolve().is_relative_to(public.resolve()):
            raise ValueError('Shared UI asset escapes public directory')
    config = None
    changed = False
    if kind == 'angular':
        import json
        config = target / 'angular.json'
        if not config.resolve().is_relative_to(target):
            raise ValueError('Angular configuration escapes frontend')
        data = json.loads(config.read_text(encoding='utf-8'))
        changed = angular_public_assets(data)
    public.mkdir(exist_ok=True)
    for name, content in files.items():
        destination = public / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding='utf-8')
    (public / 'mss-logo.png').write_bytes(logo)
    if changed:
        config.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
