"""Load packaged source templates, retaining their directory layout."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parent / 'templates'


def template_files(group: str, kind: str | None = None) -> dict[str, str]:
    if group not in {'application', 'frontends'}:
        raise ValueError('Unknown template group')
    if kind is not None and (not kind.isascii() or not kind.replace('-', '').isalnum()):
        raise ValueError('Invalid template name')
    base = _ROOT / group
    if kind is not None:
        base = base / kind
    if not base.is_dir():
        raise ValueError('Unknown template')
    result = {}
    for source in sorted(base.rglob('*.tmpl')):
        parts = list(source.relative_to(base).parts)
        parts[-1] = parts[-1][:-5]
        parts = ['.' + p[4:] if p.startswith('dot_') else p for p in parts]
        result['/'.join(parts)] = source.read_text(encoding='utf-8')
    if not result:
        raise RuntimeError(f'Empty packaged template: {base.name}')
    return result
