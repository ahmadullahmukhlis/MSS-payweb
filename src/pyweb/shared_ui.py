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
    changed = False
    for settings in (options, *(v for v in configurations.values() if "assets" in v)):
        assets = settings.setdefault("assets", [])
        if not isinstance(assets, list):
            raise ValueError("Invalid Angular assets configuration")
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
    target = Path(target)
    files = template_files('frontends', 'shared-ui')
    public = target / 'public'
    public.mkdir(exist_ok=True)
    logo_data = files.pop('mss-reference-logo.b64')
    for name, content in files.items():
        destination = public / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding='utf-8')
    (public / 'mss-logo.png').write_bytes(base64.b64decode(logo_data))
    if kind == 'angular':
        import json
        config = target / 'angular.json'
        data = json.loads(config.read_text())
        if angular_public_assets(data):
            config.write_text(json.dumps(data, indent=2) + '\n')
