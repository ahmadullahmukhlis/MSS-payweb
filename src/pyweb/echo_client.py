"""Install the optional browser broadcast client without overwriting assets."""
from importlib.resources import files
from pathlib import Path

def install_echo(directory):
    root=Path(directory).resolve(strict=True)
    if not root.is_dir(): raise ValueError("Expected asset directory")
    content=files("pyweb").joinpath("templates","echo","echo.mjs.tmpl").read_text(encoding="utf-8")
    target=root/"echo.mjs"
    with target.open("x",encoding="utf-8") as out: out.write(content)
    return target
