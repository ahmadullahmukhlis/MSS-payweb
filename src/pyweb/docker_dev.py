"""Opt-in, local Docker Compose development stack using a framework wheel."""
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess

COMPOSE = 'compose.pyweb.yaml'
DIRECTORY = 'pyweb-docker'
DOCKERFILE = '''FROM python:3.13-slim
WORKDIR /app
COPY mss_pyweb-*.whl /tmp/wheels/
RUN for wheel in /tmp/wheels/*.whl; do python -m pip install --no-cache-dir "${wheel}[postgres,mysql,redis,test,quality]" || exit 1; done && rm -rf /tmp/wheels
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["pyweb", "dev", "--host", "0.0.0.0"]
'''


def install(root, wheel, *, database='postgres', port=8000, frontend=False, frontend_port=5173, mailpit=False, mail_port=8025):
    root = Path(root).resolve()
    if not (root/'main.py').is_file() or not (root/'.env').is_file():
        raise ValueError('Run inside an initialized PyWeb application')
    if database not in ('postgres', 'mysql', 'sqlite'):
        raise ValueError('Unknown development database')
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError('Expected an unprivileged host port')
    wheel = Path(wheel).resolve(strict=True)
    if not wheel.is_file() or not re.fullmatch(r'mss_pyweb-[A-Za-z0-9_.+-]+-py3-none-any\.whl', wheel.name):
        raise ValueError('Expected an MSS PyWeb universal wheel')
    directory, compose = root/DIRECTORY, root/COMPOSE
    if any(p.exists() or p.is_symlink() for p in (directory, compose)):
        raise FileExistsError('Docker development files already exist')
    password = secrets.token_hex(24)
    environment = {'APP_ENV': 'local', 'APP_DEBUG': 'false', 'REDIS_URL': 'redis://redis:6379/0'}
    app = {'build': {'context': './'+DIRECTORY}, 'working_dir': '/app',
           'user': '${PYWEB_UID}:${PYWEB_GID}', 'volumes': ['.:/app'],
           'ports': [f'127.0.0.1:{port}:8000'], 'environment': environment,
           'depends_on': {'redis': {'condition': 'service_healthy'}},
           'healthcheck': {'test': ['CMD', 'python', '-c', 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:8000/api/health",timeout=3)'], 'interval': '5s', 'timeout': '5s', 'retries': 20}}
    services = {'app': app, 'redis': {'image': 'redis:7-alpine', 'healthcheck': {'test': ['CMD','redis-cli','ping'], 'interval': '5s', 'timeout': '3s', 'retries': 20}, 'volumes': ['redis-data:/data']}}
    volumes = {'redis-data': {}}
    if database == 'sqlite':
        environment['DATABASE_URL'] = 'sqlite:///database/app.sqlite3'
    else:
        secret = '${PYWEB_DB_PASSWORD:?Missing development database password}'
        if database == 'postgres':
            environment['DATABASE_URL'] = 'postgresql+psycopg://pyweb:'+secret+'@db:5432/pyweb'
            db = {'image': 'postgres:17-alpine', 'environment': {'POSTGRES_USER':'pyweb','POSTGRES_PASSWORD':secret,'POSTGRES_DB':'pyweb'}, 'volumes':['db-data:/var/lib/postgresql/data'], 'healthcheck': {'test':['CMD','pg_isready','-U','pyweb','-d','pyweb']}}
        else:
            environment['DATABASE_URL'] = 'mysql+pymysql://pyweb:'+secret+'@db:3306/pyweb'
            db = {'image':'mysql:8.4', 'environment': {'MYSQL_USER':'pyweb','MYSQL_PASSWORD':secret,'MYSQL_DATABASE':'pyweb','MYSQL_ROOT_PASSWORD':'${PYWEB_DB_ROOT_PASSWORD:?Missing development root password}'}, 'volumes':['db-data:/var/lib/mysql'], 'healthcheck': {'test':['CMD-SHELL','mysql --user="$${MYSQL_USER}" --password="$${MYSQL_PASSWORD}" "$${MYSQL_DATABASE}" -e "SELECT 1"']}}
        db['healthcheck'].update(interval='5s',timeout='5s',retries=30)
        services['db'] = db
        volumes['db-data'] = {}
        app['depends_on']['db'] = {'condition':'service_healthy'}
    from .docker_addons import add_services
    add_services(root, services, app_port=port, frontend=frontend, frontend_port=frontend_port, mailpit=mailpit, mail_port=mail_port)
    config = {'name':'pyweb-'+secrets.token_hex(6), 'services':services, 'volumes':volumes}
    uid = getattr(os,'getuid',lambda:1000)()
    gid = getattr(os,'getgid',lambda:1000)()
    directory.mkdir()
    created_compose = False
    try:
        (directory/'Dockerfile').write_text(DOCKERFILE,encoding='utf-8')
        (directory/'.dockerignore').write_text('*\n!Dockerfile\n!mss_pyweb-*.whl\n',encoding='utf-8')
        (directory/'.gitignore').write_text('*.whl\ndev.env\n',encoding='utf-8')
        fd = os.open(directory/'dev.env',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w',encoding='utf-8') as stream:
            stream.write(f'PYWEB_UID={uid}\nPYWEB_GID={gid}\nPYWEB_DB_PASSWORD={password}\nPYWEB_DB_ROOT_PASSWORD={secrets.token_hex(24)}\n')
        shutil.copyfile(wheel,directory/wheel.name)
        with compose.open('x',encoding='utf-8') as stream:
            created_compose = True
            json.dump(config,stream,indent=2)
            stream.write('\n')
    except BaseException:
        if created_compose: compose.unlink()
        shutil.rmtree(directory)
        raise
    return compose


def run(root, action, *, arguments=()):
    root=Path(root).resolve()
    if not (root/COMPOSE).is_file() or not (root/DIRECTORY/'dev.env').is_file():
        raise ValueError('Run pyweb docker:init first')
    actions={'up':['up','--build','--detach','--wait'], 'down':['down'], 'status':['ps'],
             'logs':['logs','--tail','100','app'], 'migrate':['exec','-T','app','pyweb','migrate'],
             'test':['exec','-T','app','python','-m','pytest']}
    if action=='exec':
        if not arguments: raise ValueError('Supply a container command')
        command=['exec','app',*arguments]
    elif action in actions and not arguments:
        command=actions[action]
    else: raise ValueError('Invalid Docker development command')
    docker=shutil.which('docker')
    if not docker: raise ValueError('Docker Engine and Compose v2 are required')
    return subprocess.run([docker,'compose','--project-directory',str(root),'--env-file',str(root/DIRECTORY/'dev.env'),'-f',str(root/COMPOSE),*command],cwd=root,check=False).returncode
