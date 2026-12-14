"""Install the optional reactive browser transport."""
from pathlib import Path
from importlib.resources import files
def install(directory):
    root=Path(directory).resolve(strict=True)
    if not root.is_dir():raise ValueError("Expected asset directory")
    target=root/"livewire.mjs"
    source=files("pyweb").joinpath("templates","livewire","client.mjs.tmpl").read_text(encoding="utf-8")
    with target.open("x",encoding="utf-8") as stream:stream.write(source)
    return target
