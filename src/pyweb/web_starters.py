"""TypeScript starter compatibility helpers."""
from pathlib import Path
from .template_loader import template_files

BUILTIN_TS = ('angular', 'next', 'nuxt')


def starter_files(kind):
    if kind not in BUILTIN_TS:
        raise ValueError('Unknown TypeScript starter')
    return template_files('frontends', kind)


def write_starter(root: Path, kind: str):
    for relative, content in starter_files(kind).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding='utf-8')
