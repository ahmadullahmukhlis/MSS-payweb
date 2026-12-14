from pathlib import Path
from importlib.resources import files

def install(directory):
    root=Path(directory).resolve(strict=True)
    if not root.is_dir():raise ValueError("Expected asset directory")
    target=root/"precognition.mjs"
    with target.open("x",encoding="utf-8") as stream:
        stream.write(files("pyweb").joinpath("templates","precognition","client.mjs.tmpl").read_text(encoding="utf-8"))
    return target
