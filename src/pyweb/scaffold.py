"""Application and web starter generation using individually editable templates."""
import re
import os
import subprocess
from pathlib import Path
from .template_loader import template_files

FRONTENDS = ('api', 'html', 'react', 'vue', 'svelte', 'vanilla', 'angular', 'next', 'nuxt', 'spring-boot')
BASE = template_files('application')


def write(root, name, content):
    root = Path(root).resolve()
    relative = Path(name)
    if relative.is_absolute() or '..' in relative.parts or not relative.parts:
        raise ValueError('Invalid starter output path')
    path = root / relative
    if not path.resolve().is_relative_to(root):
        raise ValueError('Starter output escapes destination')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def frontend(root, kind, install=False):
    if kind not in FRONTENDS:
        raise ValueError('Unknown frontend')
    if kind in ('api', 'html'):
        return
    root = Path(root)
    if kind == 'spring-boot':
        if (root / 'integrations/spring-boot').exists():
            raise ValueError('Spring Boot integration already exists')
        for name, content in template_files('frontends', kind).items():
            write(root, name, content)
        return
    target = root / 'frontend'
    if target.exists() or target.is_symlink():
        raise ValueError('frontend already exists')
    for name, content in template_files('frontends', kind).items():
        if '__MSS_LOGO_DATA__' in content:
            import base64
            logo = Path(__file__).parent / 'templates/livewire_starter/mss-logo.png'
            content = content.replace('__MSS_LOGO_DATA__', 'data:image/png;base64,' + base64.b64encode(logo.read_bytes()).decode('ascii'))
        write(target, name, content)
    # Share the exact same browser components across every npm starter.
    from .shared_ui import install_shared_ui
    install_shared_ui(target, kind)
    if install:
        print('Installing frontend dependencies with npm...', flush=True)
        subprocess.run(['npm', 'install', '--progress'], cwd=target, check=True)


def new_project(name, kind='html', install=False):
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', name):
        raise ValueError('Invalid project name')
    if kind not in FRONTENDS:
        raise ValueError('Unknown frontend')
    if type(install) is not bool:
        raise ValueError('Invalid frontend installation policy')
    from .security import Encryption
    example = BASE.get('.env.example')
    if not isinstance(example,str) or example.splitlines().count('APP_KEY=')!=1:
        raise ValueError('Missing or ambiguous APP_KEY placeholder')
    key = Encryption.key()
    if not isinstance(key, str) or not key or '\n' in key or '\r' in key:
        raise ValueError('Invalid application encryption key')
    # Validate the generated key before creating any output files.
    Encryption([key])
    root = Path(name)
    root.mkdir(exist_ok=False)
    for path, content in BASE.items():
        write(root, path, content.replace('{project}', name.lower().replace('_', '-')))
    fd = os.open(root / '.env', os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as stream:
        stream.write(example.replace('APP_KEY=\n', 'APP_KEY=' + key + '\n', 1))
    frontend(root, kind, install)
    return root
