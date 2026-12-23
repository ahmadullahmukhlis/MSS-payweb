"""Install one dependency-free UI library into every generated npm starter."""
from pathlib import Path
from .template_loader import template_files

def install_shared_ui(target, kind):
    target = Path(target)
    files = template_files('frontends', 'shared-ui')
    public = target / 'public'
    public.mkdir(exist_ok=True)
    for name, content in files.items():
        destination = public / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding='utf-8')
    logo = Path(__file__).parent / 'templates/livewire_starter/mss-logo.png'
    (public / 'mss-logo.png').write_bytes(logo.read_bytes())
    if kind == 'angular':
        import json
        config = target / 'angular.json'
        data = json.loads(config.read_text())
        options = data['projects']['pyweb']['architect']['build']['options']
        options.setdefault('assets', []).append({'glob': '**/*', 'input': 'public', 'output': '/'})
        config.write_text(json.dumps(data, indent=2) + '\n')
