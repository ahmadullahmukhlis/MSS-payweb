"""Install an opt-in DOM controller alongside the existing reactive transport."""
from pathlib import Path
from importlib.resources import files
def install(directory):
    root=Path(directory).resolve(strict=True)
    if not (root/"livewire.mjs").is_file():raise ValueError("Install livewire browser transport first")
    target=root/"livewire-dom.mjs"
    with target.open("x",encoding="utf-8") as stream:
        stream.write(files("pyweb").joinpath("templates","livewire_dom","controller.mjs.tmpl").read_text(encoding="utf-8"))
    return target
