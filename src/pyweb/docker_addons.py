"""Optional development-only frontend and mail services for Compose."""
import json


FRONTENDS = {
    'vite': ('vite', '--host 0.0.0.0 --port 5173 --strictPort'),
    '@angular/cli': ('ng', 'serve --host 0.0.0.0 --port 5173'),
    'next': ('next', 'dev --hostname 0.0.0.0 --port 5173'),
    'nuxt': ('nuxt', 'dev --host 0.0.0.0 --port 5173'),
}


def _port(value):
    if type(value) is not int or not 1024 <= value <= 65535:
        raise ValueError('Expected an unprivileged service port')
    return value


def add_services(root, services, *, app_port, frontend=False, frontend_port=5173,
                 mailpit=False, mail_port=8025):
    """Mutate only the in-memory configuration after every option validates."""
    if type(frontend) is not bool or type(mailpit) is not bool:
        raise ValueError('Expected boolean add-on flags')
    ports = [_port(app_port)]
    additions = {}
    if frontend:
        ports.append(_port(frontend_port))
        directory = root / 'frontend'
        manifest = directory / 'package.json'
        if directory.is_symlink() or manifest.is_symlink() or not manifest.is_file():
            raise ValueError('Generate a supported npm frontend first')
        data = json.loads(manifest.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            raise ValueError('Invalid frontend package manifest')
        dependencies = data.get('dependencies', {})
        development = data.get('devDependencies', {})
        if not isinstance(dependencies, dict) or not isinstance(development, dict):
            raise ValueError('Invalid frontend dependencies')
        matches = [key for key in FRONTENDS if key in dependencies or key in development]
        if len(matches) != 1:
            raise ValueError('Expected exactly one supported frontend development tool')
        binary, arguments = FRONTENDS[matches[0]]
        command = ('if [ -f package-lock.json ]; then npm ci --no-audit --no-fund; '
                   'else npm install --no-audit --no-fund; fi && '
                   f'exec ./node_modules/.bin/{binary} {arguments}')
        additions['frontend'] = {
            'image': 'node:22-bookworm-slim', 'working_dir': '/frontend',
            'user': '${PYWEB_UID}:${PYWEB_GID}', 'volumes': ['./frontend:/frontend'],
            'environment': {'HOME': '/tmp', 'PYWEB_API_URL': 'http://app:8000'},
            'ports': [f'127.0.0.1:{frontend_port}:5173'],
            'depends_on': {'app': {'condition': 'service_healthy'}},
            'command': ['sh', '-ec', command],
            'healthcheck': {'test': ['CMD', 'node', '-e',
                'fetch("http://127.0.0.1:5173/api/health").then(async r=>{if(!r.ok || (await r.json()).status!=="ok")process.exit(1)}).catch(()=>process.exit(1))'],
                'interval': '5s', 'timeout': '5s', 'retries': 60, 'start_period': '60s'},
        }
    if mailpit:
        ports.append(_port(mail_port))
        additions['mailpit'] = {'image': 'axllent/mailpit:v1.34',
            'ports': [f'127.0.0.1:{mail_port}:8025']}
    if len(set(ports)) != len(ports):
        raise ValueError('Development service host ports must be distinct')
    if set(additions) & set(services):
        raise ValueError('Development service already configured')
    services.update(additions)
    if mailpit:
        services['app']['environment'].update(MAIL_HOST='mailpit', MAIL_PORT='1025', MAIL_STARTTLS='false')
