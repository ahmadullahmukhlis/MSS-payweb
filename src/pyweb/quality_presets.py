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
