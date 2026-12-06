from pathlib import Path
import json,re,sys,subprocess
from .web_starters import BUILTIN_TS, write_starter
BASE={
'main.py':'''from pyweb import Application, Settings, Database
from pyweb.auth import Auth
from pyweb.social import SocialLogin, SocialConfig
from pyweb.security import Encryption
from pyweb.advanced import Flags, Metrics
import os
from pyweb.services import Views
from pyweb.queue import Queue
from routes.web import router as web
from routes.api import router as api
from app.jobs import register
settings=Settings.load()
db=Database(settings.database_url)
key=os.getenv("APP_KEY")
if settings.environment=="production" and (not key or settings.debug):
    raise RuntimeError("Production requires APP_KEY and APP_DEBUG=false")
auth=Auth(db,secure_cookies=settings.environment != "local",encryption=Encryption([key]) if key else None)
flags=Flags(db)
metrics=Metrics()
queue=Queue(db)
register(queue)
app=Application(web,settings=settings)
app.container.instance(Database,db)
app.container.instance(Flags,flags)
metrics.attach(app)
app.include_router(api,prefix='/api')
app.include_router(auth.router,prefix='/api')
providers={}
for name in ('google','github'):
    prefix=name.upper()+'_OAUTH_'
    values=[os.getenv(prefix+part) for part in ('CLIENT_ID','CLIENT_SECRET','CALLBACK')]
    if any(values):
        if not all(values): raise RuntimeError('Incomplete OAuth settings for '+name)
        providers[name]=SocialConfig(*values)
if providers:
    app.include_router(SocialLogin(auth,providers).router,prefix='/api')
from pyweb.distributed import DatabaseCache, BroadcastBus, SharedRateLimiter
from pyweb.operations import operator_router
from pyweb.inertia_starter import mount_inertia
if os.getenv("PYWEB_SHARED_RATE_LIMIT", "false").lower()=="true":
    auth.limiter=SharedRateLimiter(db)
cache=DatabaseCache(db)
broadcasts=BroadcastBus(db)
app.container.instance(DatabaseCache,cache)
app.container.instance(BroadcastBus,broadcasts)
if os.getenv('PYWEB_OPERATOR_IDS'):
    app.include_router(operator_router(auth,queue,metrics,[int(v) for v in os.environ['PYWEB_OPERATOR_IDS'].split(',')]),prefix='/api')
mount_inertia(app)
if os.getenv('PYWEB_OAUTH_CLIENTS'):
    import json, base64
    from pyweb.oauth import OAuthServer, PublicClient
    if not key: raise RuntimeError('APP_KEY is required for OAuth delegation')
    clients={k:PublicClient(**v) for k,v in json.loads(os.environ['PYWEB_OAUTH_CLIENTS']).items()}
    app.include_router(OAuthServer(auth,clients,base64.urlsafe_b64decode(key)).router)
if os.getenv('PYWEB_PASSKEY_RP_ID'):
    from pyweb.passkeys import Passkeys
    from pyweb.passkey_routes import passkey_router
    passkeys=Passkeys(db,os.environ['PYWEB_PASSKEY_RP_ID'],os.environ['PYWEB_PASSKEY_ORIGIN'])
    app.include_router(passkey_router(auth,passkeys),prefix='/api')
''',
'routes/web.py':'''from pyweb import Router
from pyweb.services import Views
router=Router()
views=Views('resources/views')
@router.get('/')
def home(): return views.render('welcome.html', title='Welcome to PyWeb')
''',
'routes/api.py':'''from pyweb import Router
router=Router()
@router.get('/health')
def health(): return {'status':'ok','framework':'PyWeb'}
@router.websocket('/ws')
async def echo(socket: __import__('fastapi').WebSocket):
    from starlette.websockets import WebSocketDisconnect
    await socket.accept()
    try:
        while True: await socket.send_text(await socket.receive_text())
    except WebSocketDisconnect: pass
''',
'app/jobs/__init__.py':'''def register(queue):
    queue.register('example', lambda payload: print(payload))
''',
'app/schedule.py':'''from pyweb import Scheduler
scheduler=Scheduler()
''',
'database/seeders.py':'''def run(db):
    # Add application seed records here.
    pass
''',
'database/migrations/0001_initial.py':'''import sqlalchemy as sa

def upgrade(op):
    op.create_table('users',sa.Column('id',sa.Integer,primary_key=True),sa.Column('email',sa.String(254),nullable=False,unique=True),sa.Column('password_hash',sa.String(512),nullable=False))
    op.create_table('auth_tokens',sa.Column('digest',sa.String(64),primary_key=True),sa.Column('user_id',sa.Integer,sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('expires',sa.Integer,nullable=False))
    op.create_table('jobs',sa.Column('id',sa.Integer,primary_key=True),sa.Column('name',sa.String(200),nullable=False),sa.Column('payload',sa.Text,nullable=False),sa.Column('state',sa.String(20),nullable=False),sa.Column('attempts',sa.Integer,nullable=False),sa.Column('available',sa.Integer,nullable=False),sa.Column('error',sa.Text))

def downgrade(op):
    op.drop_table('jobs'); op.drop_table('auth_tokens'); op.drop_table('users')
''',
'database/migrations/0002_framework_services.py':'import sqlalchemy as sa\n\ndef upgrade(op):\n    op.add_column(\'jobs\',sa.Column(\'lease_until\',sa.Integer,nullable=True))\n    op.add_column(\'jobs\',sa.Column(\'lease_token\',sa.String(64),nullable=True))\n    op.execute(sa.text("UPDATE jobs SET state=\'pending\' WHERE state=\'running\'"))\n    op.create_table(\'browser_sessions\',sa.Column(\'digest\',sa.String(64),primary_key=True),sa.Column(\'user_id\',sa.Integer,sa.ForeignKey(\'users.id\',ondelete=\'CASCADE\'),nullable=False),sa.Column(\'csrf\',sa.String(64),nullable=False),sa.Column(\'expires\',sa.Integer,nullable=False))\n    op.create_index(\'ix_browser_sessions_user_id\',\'browser_sessions\',[\'user_id\'])\n    op.create_index(\'ix_browser_sessions_expires\',\'browser_sessions\',[\'expires\'])\n    op.create_table(\'account_states\',sa.Column(\'user_id\',sa.Integer,sa.ForeignKey(\'users.id\',ondelete=\'CASCADE\'),primary_key=True),sa.Column(\'verified\',sa.Integer,nullable=False),sa.Column(\'mfa_secret\',sa.String(512)),sa.Column(\'last_step\',sa.Integer,nullable=False))\n    op.create_table(\'account_actions\',sa.Column(\'digest\',sa.String(64),primary_key=True),sa.Column(\'user_id\',sa.Integer,sa.ForeignKey(\'users.id\',ondelete=\'CASCADE\'),nullable=False),sa.Column(\'purpose\',sa.String(30),nullable=False),sa.Column(\'expires\',sa.Integer,nullable=False))\n    op.create_index(\'ix_account_actions_user_id\',\'account_actions\',[\'user_id\'])\n    op.create_table(\'feature_flags\',sa.Column(\'name\',sa.String(150),primary_key=True),sa.Column(\'enabled\',sa.Integer,nullable=False))\n\ndef downgrade(op):\n    for name in (\'feature_flags\',\'account_actions\',\'account_states\',\'browser_sessions\'): op.drop_table(name)\n    op.drop_column(\'jobs\',\'lease_token\'); op.drop_column(\'jobs\',\'lease_until\')\n',
'database/migrations/0003_social_recovery.py':"import sqlalchemy as sa\n\ndef upgrade(op):\n    op.create_table('mfa_recovery_codes',sa.Column('digest',sa.String(64),primary_key=True),sa.Column('user_id',sa.Integer,sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False))\n    op.create_index('ix_mfa_recovery_codes_user_id','mfa_recovery_codes',['user_id'])\n    op.create_table('social_attempts',sa.Column('state_digest',sa.String(64),primary_key=True),sa.Column('browser_digest',sa.String(64),nullable=False),sa.Column('provider',sa.String(32),nullable=False),sa.Column('verifier',sa.String(128),nullable=False),sa.Column('nonce',sa.String(128),nullable=False),sa.Column('expires',sa.Integer,nullable=False))\n    op.create_index('ix_social_attempts_expires','social_attempts',['expires'])\n    op.create_table('social_identities',sa.Column('provider',sa.String(32),primary_key=True),sa.Column('subject',sa.String(255),primary_key=True),sa.Column('user_id',sa.Integer,sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.UniqueConstraint('provider','user_id'))\n    op.create_index('ix_social_identities_user_id','social_identities',['user_id'])\n\ndef downgrade(op):\n    for name in ('social_identities','social_attempts','mfa_recovery_codes'): op.drop_table(name)\n",
'database/migrations/0005_oauth_grants.py':"import sqlalchemy as sa\n\ndef upgrade(op):\n    op.create_table('pyweb_oauth_grants',sa.Column('digest',sa.String(64),primary_key=True),sa.Column('kind',sa.String(12),nullable=False),sa.Column('client_id',sa.String(128),nullable=False),sa.Column('session_id',sa.String(64),sa.ForeignKey('browser_sessions.digest',ondelete='CASCADE'),nullable=False),sa.Column('redirect_uri',sa.String(1024),nullable=False),sa.Column('challenge',sa.String(43),nullable=False),sa.Column('expires',sa.Integer,nullable=False))\n    op.create_index('ix_pyweb_oauth_grants_session_id','pyweb_oauth_grants',['session_id'])\n    op.create_index('ix_pyweb_oauth_grants_expires','pyweb_oauth_grants',['expires'])\n    op.create_table('pyweb_rate_windows',sa.Column('key',sa.String(64),primary_key=True),sa.Column('hits',sa.Integer,nullable=False),sa.Column('expires',sa.Integer,nullable=False))\n    op.create_index('ix_pyweb_rate_windows_expires','pyweb_rate_windows',['expires'])\n\ndef downgrade(op):\n    op.drop_table('pyweb_rate_windows')\n    op.drop_table('pyweb_oauth_grants')\n",
'database/migrations/0004_platform_services.py':"import sqlalchemy as sa\n\ndef upgrade(op):\n    op.create_table('pyweb_cache',sa.Column('key',sa.String(255),primary_key=True),sa.Column('value',sa.Text,nullable=False),sa.Column('expires',sa.Integer,nullable=False))\n    op.create_index('ix_pyweb_cache_expires','pyweb_cache',['expires'])\n    op.create_table('pyweb_leases',sa.Column('key',sa.String(255),primary_key=True),sa.Column('owner',sa.String(64),nullable=False),sa.Column('expires',sa.Integer,nullable=False))\n    op.create_index('ix_pyweb_leases_expires','pyweb_leases',['expires'])\n    op.create_table('pyweb_broadcasts',sa.Column('id',sa.Integer,primary_key=True),sa.Column('channel',sa.String(160),nullable=False),sa.Column('payload',sa.Text,nullable=False),sa.Column('created',sa.Integer,nullable=False))\n    op.create_index('ix_pyweb_broadcasts_channel','pyweb_broadcasts',['channel']);op.create_index('ix_pyweb_broadcasts_created','pyweb_broadcasts',['created'])\n    op.create_table('pyweb_vectors',sa.Column('collection',sa.String(120),primary_key=True),sa.Column('key',sa.String(180),primary_key=True),sa.Column('vector',sa.Text,nullable=False),sa.Column('text',sa.Text,nullable=False))\n    op.create_table('pyweb_billing_events',sa.Column('id',sa.String(255),primary_key=True),sa.Column('kind',sa.String(120),nullable=False),sa.Column('created',sa.Integer,nullable=False))\n    op.create_table('pyweb_subscriptions',sa.Column('id',sa.String(255),primary_key=True),sa.Column('customer',sa.String(255),nullable=False),sa.Column('status',sa.String(40),nullable=False),sa.Column('event_time',sa.Integer,nullable=False))\n    op.create_index('ix_pyweb_subscriptions_customer','pyweb_subscriptions',['customer'])\n    op.create_table('pyweb_passkeys',sa.Column('id',sa.String(1024),primary_key=True),sa.Column('user_id',sa.Integer,sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('public_key',sa.LargeBinary,nullable=False),sa.Column('sign_count',sa.Integer,nullable=False))\n    op.create_index('ix_pyweb_passkeys_user_id','pyweb_passkeys',['user_id'])\n    op.create_table('pyweb_passkey_ceremonies',sa.Column('digest',sa.String(64),primary_key=True),sa.Column('user_id',sa.Integer,sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('purpose',sa.String(20),nullable=False),sa.Column('challenge',sa.LargeBinary,nullable=False),sa.Column('expires',sa.Integer,nullable=False))\n    op.create_index('ix_pyweb_passkey_ceremonies_expires','pyweb_passkey_ceremonies',['expires'])\n\ndef downgrade(op):\n    for name in ('pyweb_passkey_ceremonies','pyweb_passkeys','pyweb_subscriptions','pyweb_billing_events','pyweb_vectors','pyweb_broadcasts','pyweb_leases','pyweb_cache'):op.drop_table(name)\n",
'resources/views/welcome.html':'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{{ title }}</title><style>body{font:18px system-ui;background:#f7f8fa;color:#15263b;max-width:760px;margin:10vh auto;padding:24px}a{color:#1366c4}main{background:white;padding:36px;border-radius:16px;border:1px solid #ddd}</style><main><h1>{{ title }}</h1><p>An independent Python framework inspired by Laravel.</p><p><a href="/docs">API documentation</a> · <a href="/api/health">Health check</a></p></main></html>''',
'.env.example':'APP_NAME=PyWeb\nAPP_ENV=local\nAPP_DEBUG=false\nDATABASE_URL=sqlite:///database/app.sqlite3\nCORS_ORIGINS=\nAPP_KEY=\nGOOGLE_OAUTH_CLIENT_ID=\nGOOGLE_OAUTH_CLIENT_SECRET=\nGOOGLE_OAUTH_CALLBACK=\nGITHUB_OAUTH_CLIENT_ID=\nGITHUB_OAUTH_CLIENT_SECRET=\nGITHUB_OAUTH_CALLBACK=\nPYWEB_OPERATOR_IDS=\nPYWEB_OAUTH_CLIENTS=\nPYWEB_PASSKEY_RP_ID=\nPYWEB_PASSKEY_ORIGIN=\nPYWEB_SHARED_RATE_LIMIT=false\n',
'.gitignore':'.env\n.venv/\n__pycache__/\n*.sqlite3\n.pytest_cache/\nnode_modules/\ndist/\n',
'pyproject.toml':'[project]\nname = "{project}"\nversion = "0.1.0"\nrequires-python = ">=3.11"\ndependencies = ["mss-pyweb>=0.4.0a2"]\n[dependency-groups]\ndev = ["pytest>=8"]\n',
 'tests/test_app.py':'''from fastapi.testclient import TestClient
from main import app

def test_health():
    with TestClient(app) as client:
        assert client.get('/api/health').json()['status']=='ok'
''',
'Dockerfile':'''FROM python:3.13-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir "mss-pyweb>=0.4.0a2"
EXPOSE 8000
CMD ["pyweb", "serve", "--host", "0.0.0.0"]
''',
'.dockerignore':'.env\n.venv\n.git\nnode_modules\n*.sqlite3\n',
'.github/workflows/test.yml':'''name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: '3.13'}
      - run: pip install "mss-pyweb>=0.4.0a2" pytest
      - run: python -m pytest
''',
'README.md':'''# PyWeb application\nRun `pyweb migrate`, then `pyweb dev`. API docs: http://127.0.0.1:8000/docs.\nIf the framework is not published, install it from the local source first. Use `pyweb frontend --help` for frontend integration.\nDocker and CI templates require access to the framework package; adapt them to local source until published.\n'''
}
FRONTENDS=('api','html','react','vue','svelte','vanilla','angular','next','nuxt','spring-boot')
CSS='body{font-family:system-ui;margin:0;background:#f4f6fa;color:#14263d}main{max-width:720px;margin:10vh auto;padding:32px;background:white;border-radius:16px}button{padding:10px 16px}a{color:#175cb5}'
JS='''export async function health(){const r=await fetch('/api/health');if(!r.ok)throw Error('API unavailable');return await r.json();}\nexport async function login(email,password){const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email,password})});if(!r.ok)throw Error('Login failed');return await r.json();}\n'''
def write(root,name,content):
    p=root/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(content,encoding='utf-8')
def frontend(root,kind,install=False):
    if kind in ('api','html'): return
    if kind not in FRONTENDS: raise ValueError('Unknown frontend')
    f=root/'frontend'
    if f.exists(): raise ValueError('frontend already exists')
    if kind in BUILTIN_TS:
        write_starter(f,kind)
        if install: subprocess.run(['npm','install'],cwd=f,check=True)
        return
    if kind=='spring-boot':
        write(root,'integrations/spring-boot/HealthClient.java','''import org.springframework.web.client.RestClient;
public class HealthClient {
    private final RestClient client = RestClient.create("http://localhost:8000");
    public String health() { return client.get().uri("/api/health").retrieve().body(String.class); }
}
'''); write(root,'integrations/spring-boot/README.md','Use this class inside a Spring Boot 3.2+ application with spring-boot-starter-web. Configure the base URL in production. Spring Boot is a backend client, not a frontend.'); return
    from . import browser_auth as browser
    deps={}; dev={'vite':'^6.0.0'}; plugin=''; plugins='[]'; entry='main.js'
    if kind=='react':
        deps={'react':'^19.0.0','react-dom':'^19.0.0'}; dev['@vitejs/plugin-react']='^4.3.0'; plugin="import react from '@vitejs/plugin-react'"; plugins='[react()]'; entry='main.jsx'; code=browser.REACT
    elif kind=='vue':
        deps={'vue':'^3.5.0'}; dev['@vitejs/plugin-vue']='^5.2.0'; plugin="import vue from '@vitejs/plugin-vue'"; plugins='[vue()]'; code="import {createApp} from 'vue';import App from './App.vue';import './style.css';createApp(App).mount('#app');"; write(f,'src/App.vue',browser.VUE)
    elif kind=='svelte':
        deps={'svelte':'^5.0.0'}; dev['@sveltejs/vite-plugin-svelte']='^5.0.0'; plugin="import {svelte} from '@sveltejs/vite-plugin-svelte'"; plugins='[svelte()]'; code="import {mount} from 'svelte';import App from './App.svelte';import './style.css';mount(App,{target:document.getElementById('app')});"; write(f,'src/App.svelte',browser.SVELTE)
    else: code=browser.VANILLA
    write(f,'package.json',json.dumps({'name':'pyweb-frontend','private':True,'type':'module','scripts':{'dev':'vite','build':'vite build','preview':'vite preview'},'dependencies':deps,'devDependencies':dev},indent=2))
    write(f,'vite.config.js',f"import {{defineConfig}} from 'vite';{plugin};export default defineConfig({{plugins:{plugins},server:{{proxy:{{'/api':process.env.PYWEB_API_URL || 'http://127.0.0.1:8000'}}}}}});")
    write(f,'index.html',f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PyWeb</title><div id="app"></div><script type="module" src="/src/{entry}"></script></html>')
    write(f,'src/'+entry,code);write(f,'src/api.js',browser.API);write(f,'src/account.js',browser.WIDGET);write(f,'src/style.css',CSS+browser.CSS)
    if install: subprocess.run(['npm','install'],cwd=f,check=True)
def new_project(name,kind='html',install=False):
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*',name): raise ValueError('Invalid project name')
    if kind not in FRONTENDS: raise ValueError('Unknown frontend')
    root=Path(name); root.mkdir(exist_ok=False)
    for path,content in BASE.items(): write(root,path,content.replace('{project}',name.lower().replace('_','-')))
    for folder in ['app','app/controllers','app/models','app/middleware','app/providers','app/events','app/listeners','app/services','app/policies','app/requests','app/notifications','routes','config','database','database/factories','database/migrations']:
        write(root,folder+'/__init__.py','')
    for folder in ['storage/app','storage/logs','public']: write(root,folder+'/.gitkeep','')
    from .security import Encryption
    write(root,'.env',BASE['.env.example'].replace('APP_KEY=\n','APP_KEY='+Encryption.key()+'\n')); (root/'.env').chmod(0o600); frontend(root,kind,install); return root
