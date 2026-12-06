"""Local deployment checks. Passing is not a production security certification."""
import os
from pathlib import Path
from sqlalchemy.engine import make_url
from .security import Encryption
from .config import Settings

def checks(settings=None, env=None, root=None):
    settings=settings or Settings.load(); env=os.environ if env is None else env; root=Path(root or Path.cwd()); issues=[]
    def add(level,code,message): issues.append({'level':level,'code':code,'message':message})
    if settings.environment!='production': add('warning','environment','Set APP_ENV=production for a deployed application')
    if settings.debug: add('error','debug','Disable APP_DEBUG')
    try: Encryption([env.get('APP_KEY','')])
    except (ValueError,TypeError): add('error','key','Set a valid generated APP_KEY; never commit it')
    try:
        url=make_url(settings.database_url)
        if url.get_backend_name()=='sqlite': add('warning','sqlite','SQLite is not recommended for multi-worker production services')
    except Exception: add('error','database','Invalid DATABASE_URL')
    for origin in settings.cors_origins:
        if origin=='*' or (settings.environment=='production' and not origin.startswith('https://')): add('error','cors','Use explicit HTTPS CORS origins in production')
    if (root/'.env').exists() and (root/'.env').stat().st_mode & 0o077: add('error','env_permissions','Restrict .env permissions (chmod 600 .env)')
    for provider in ('GOOGLE','GITHUB'):
        vals=[env.get(provider+'_OAUTH_'+k) for k in ('CLIENT_ID','CLIENT_SECRET','CALLBACK')]
        if any(vals) and not all(vals): add('error','oauth_config','Incomplete '+provider+' OAuth configuration')
        if settings.environment=='production' and vals[-1] and not vals[-1].startswith('https://'): add('error','oauth_tls','Use HTTPS for '+provider+' OAuth callback')
    if env.get('PYWEB_OAUTH_CLIENTS'): add('warning','oauth_experimental','Experimental authorization server requires external conformance and security review')
    if env.get('PYWEB_PASSKEY_RP_ID'): add('warning','passkeys_experimental','Passkey integration requires browser and authenticator verification')
    if (root/'frontend/package.json').exists() and not (root/'frontend/package-lock.json').exists(): add('warning','frontend_lock','Generate and commit a reviewed npm lockfile')
    return issues
