from pathlib import Path
from .template_loader import template_files


def install(root):
    path=Path(root)/'public'/'pyweb-components.js'
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as stream:
        stream.write(template_files('application')['public/pyweb-components.js'])
    return path


def install_live(root):
    path=Path(root)/'public'/'pyweb-live.mjs'
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as stream:
        stream.write(template_files('application')['public/pyweb-live.mjs'])
    return path
