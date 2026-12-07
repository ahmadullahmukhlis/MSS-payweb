"""Experimental, opt-in OAuth authorization-code delegation for public and confidential clients.
Not an OIDC identity provider or a certified production authorization server.
"""
import base64, hashlib, hmac, re, secrets, time
from dataclasses import dataclass, field
from html import escape
from binascii import Error as Base64Error
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlalchemy import String, Integer, ForeignKey, delete, update
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model
from .security import BrowserSession, Signer, digest

SAFE = {'Cache-Control':'no-store','Pragma':'no-cache','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'none'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"}
VERIFIER = re.compile(r'[A-Za-z0-9._~-]{43,128}\Z')
CHALLENGE = re.compile(r'[A-Za-z0-9_-]{43}\Z')

class OAuthGrant(Model):
    __tablename__ = 'pyweb_oauth_grants'
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str] = mapped_column(String(12))
    client_id: Mapped[str] = mapped_column(String(128))
    session_id: Mapped[str] = mapped_column(ForeignKey('browser_sessions.digest',ondelete='CASCADE'),index=True)
    redirect_uri: Mapped[str] = mapped_column(String(1024))
    challenge: Mapped[str] = mapped_column(String(43))
    expires: Mapped[int] = mapped_column(Integer,index=True)

@dataclass(frozen=True)
class PublicClient:
    name: str
    redirect_uri: str
    def __post_init__(self):
        url = urlsplit(self.redirect_uri)
        if (not self.name or len(self.name)>128 or len(self.redirect_uri)>1024 or not url.hostname or url.username or url.password or url.fragment or url.query or any(c.isspace() or ord(c)<32 or c=='\\' for c in self.redirect_uri) or not (url.scheme=='https' or (url.scheme=='http' and url.hostname in ('localhost','127.0.0.1','::1')))):
            raise ValueError('Invalid public-client redirect URI')

@dataclass(frozen=True)
class ConfidentialClient(PublicClient):
    """The registered secret is a SHA-256 digest of a random high-entropy secret."""
    secret_digest: str = field(repr=False)
    refresh_enabled: bool = False

    def __post_init__(self):
        super().__post_init__()
        if type(self.refresh_enabled) is not bool:
            raise ValueError('refresh_enabled must be boolean')
        if urlsplit(self.redirect_uri).scheme != 'https':
            raise ValueError('Confidential clients require HTTPS redirects')
        if not isinstance(self.secret_digest,str) or not re.fullmatch(r'[0-9a-f]{64}',self.secret_digest):
            raise ValueError('Expected lowercase SHA-256 client secret digest')


def client_auth(request, data, clients):
    # Only client_secret_basic and unauthenticated public clients are supported.
    # IDs and generated secrets are URL-safe, so RFC 6749 form encoding is unchanged.
    if 'client_secret' in data:
        return None
    headers=request.headers.getlist('authorization')
    if not headers:
        client=clients.get(data.get('client_id'))
        if type(client) is PublicClient:
            return data['client_id'],client
        return None
    if len(headers)!=1 or len(headers[0])>2048:
        return None
    scheme,separator,encoded=headers[0].partition(' ')
    if not separator or scheme.lower()!='basic':
        return None
    try:
        raw=base64.b64decode(encoded,validate=True).decode('ascii')
        client_id,separator,secret=raw.partition(':')
    except (ValueError,UnicodeError,Base64Error):
        return None
    if not separator or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',client_id) or not re.fullmatch(r'[A-Za-z0-9_-]{43,128}',secret):
        return None
    if 'client_id' in data and data['client_id']!=client_id:
        return None
    client=clients.get(client_id)
    if not isinstance(client,ConfidentialClient):
        return None
    if not hmac.compare_digest(client.secret_digest,digest(secret)):
        return None
    return client_id,client


def invalid_client():
    return JSONResponse({'error':'invalid_client'},status_code=401,
                        headers={**SAFE,'WWW-Authenticate':'Basic realm="PyWeb OAuth"'})



async def form(request):
    if request.headers.get('content-type','').split(';')[0].strip().lower()!='application/x-www-form-urlencoded':
        raise ValueError('Expected form encoding')
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>16384: raise ValueError('Form too large')
        raw.extend(chunk)
    fields=parse_qs(raw.decode('utf-8'),keep_blank_values=True,strict_parsing=True,max_num_fields=16)
    if any(len(v)!=1 for v in fields.values()): raise ValueError('Duplicate field')
    return {k:v[0] for k,v in fields.items()}

def error(kind,status=400): return JSONResponse({'error':kind},status_code=status,headers=SAFE)

def redirect(uri,**fields):
    u=urlsplit(uri)
    return RedirectResponse(urlunsplit((u.scheme,u.netloc,u.path,urlencode(fields),'')),303,headers=SAFE)

def pkce(verifier): return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode('ascii')).digest()).rstrip(b'=').decode('ascii')

REFRESH = re.compile(r'[a-f0-9]{32}\.[A-Za-z0-9_-]{43}\Z')


def _family_digest(family):
    return digest('refresh-family:'+family)


def _issue_tokens(s, client_id, client, sid, now, expiry, family='', refresh=False):
    ttl=min(900,expiry-now)
    access=secrets.token_urlsafe(32)
    s.add(OAuthGrant(digest=digest(access),kind='access',client_id=client_id,session_id=sid,
                     redirect_uri=client.redirect_uri,challenge=family,expires=now+ttl))
    result={'access_token':access,'token_type':'Bearer','expires_in':ttl,'scope':'profile:read'}
    if refresh:
        raw=family+'.'+secrets.token_urlsafe(32)
        s.add(OAuthGrant(digest=digest(raw),kind='refresh',client_id=client_id,session_id=sid,
                         redirect_uri=client.redirect_uri,challenge=family,expires=expiry))
        result['refresh_token']=raw
    return result


def _lock_family(s, client_id, client, raw, now):
    if not isinstance(client,ConfidentialClient) or not client.refresh_enabled or not REFRESH.fullmatch(raw):
        return None
    family=raw.split('.',1)[0]
    # Acquire a write lock on the stable family row BEFORE reading the token.
    # MySQL reports matched rows via SQLAlchemy; SQLite serializes writers.
    locked=s.execute(update(OAuthGrant).where(
        OAuthGrant.digest==_family_digest(family),OAuthGrant.kind=='family',
        OAuthGrant.client_id==client_id,OAuthGrant.redirect_uri==client.redirect_uri,
        OAuthGrant.expires>now).values(expires=OAuthGrant.expires)).rowcount
    if locked!=1:
        return None
    row=s.get(OAuthGrant,digest(raw),with_for_update=True)
    if not row or row.kind not in ('refresh','used_refresh') or row.challenge!=family or row.client_id!=client_id or row.expires<=now:
        return None
    return row


def _revoke_family(s, client_id, family):
    s.execute(delete(OAuthGrant).where(OAuthGrant.client_id==client_id,OAuthGrant.challenge==family,
              OAuthGrant.kind.in_(('family','refresh','used_refresh','access'))))


def _rotate(s, client_id, client, raw, now):
    row=_lock_family(s,client_id,client,raw,now)
    if row is None:
        return None
    family=row.challenge
    if row.kind=='used_refresh':
        _revoke_family(s,client_id,family)
        return None
    session=s.get(BrowserSession,row.session_id)
    if not session or session.expires<=now:
        _revoke_family(s,client_id,family)
        return None
    sid,expiry=row.session_id,min(row.expires,session.expires)
    row.kind='used_refresh'
    s.execute(delete(OAuthGrant).where(OAuthGrant.client_id==client_id,
        OAuthGrant.challenge==family,OAuthGrant.kind=='access'))
    return _issue_tokens(s,client_id,client,sid,now,expiry,family,refresh=True)

class OAuthServer:
    def __init__(self,auth,clients,signing_key):
        self.db=auth.db; self.auth=auth; self.clients=dict(clients); self.signer=Signer(signing_key)
        if any(not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',k) for k in clients): raise ValueError('Invalid client identifier')
        self.router=APIRouter(prefix='/oauth',tags=['experimental oauth'])
        def limited(request):
            if not auth.limiter.allow('oauth:'+ (request.client.host if request.client else 'unknown')): raise HTTPException(429,'Too many attempts',headers=SAFE)
        def browser(request):
            sid=digest(request.cookies.get(auth.sessions.cookie,''))
            with self.db.transaction() as s:
                row=s.get(BrowserSession,sid)
                if not row or row.expires<=time.time(): raise HTTPException(401,'Sign in on the authorization server first',headers=SAFE)
            return sid
        def valid(data):
            client=self.clients.get(data.get('client_id'))
            if not client or data.get('redirect_uri')!=client.redirect_uri: raise ValueError('Unknown client or redirect URI')
            if data.get('response_type')!='code' or data.get('scope')!='profile:read' or data.get('code_challenge_method')!='S256' or not CHALLENGE.fullmatch(data.get('code_challenge','')) or not 1<=len(data.get('state',''))<=512: raise ValueError('Unsupported authorization request')
            return client
        @self.router.get('/authorize',response_class=HTMLResponse)
        def authorize(request:Request):
            limited(request)
            data=dict(request.query_params)
            if len(request.query_params.multi_items())!=len(data): return error('invalid_request')
            try: client=valid(data)
            except ValueError: return error('invalid_request')
            sid=browser(request)
            token=self.signer.sign({'purpose':'oauth-consent','sid':sid,'data':data},ttl=180)
            refresh_notice=' The backend may renew this access until your session expires.' if isinstance(client,ConfidentialClient) and client.refresh_enabled else ''
            return HTMLResponse('<!doctype html><html lang="en"><meta charset="utf-8"><title>Authorize application</title><h1>Authorize '+escape(client.name)+'</h1><p>Allow access to your PyWeb user identifier (profile:read)?'+refresh_notice+'</p><form method="post"><input type="hidden" name="consent" value="'+escape(token,quote=True)+'"><button name="decision" value="allow">Allow</button> <button name="decision" value="deny">Deny</button></form></html>',headers=SAFE)
        @self.router.post('/authorize')
        async def consent(request:Request):
            limited(request); sid=browser(request)
            try:
                data=await form(request); payload=self.signer.verify(data['consent']); params=payload['data']; client=valid(params)
                if payload['purpose']!='oauth-consent' or not hmac.compare_digest(payload['sid'],sid) or data.get('decision') not in ('allow','deny'): raise ValueError
            except (ValueError,KeyError,TypeError,UnicodeError): return error('invalid_request')
            approved=data['decision']=='allow'
            code=secrets.token_urlsafe(32) if approved else None
            with self.db.transaction() as s:
                # A consent form can be submitted only once, even in parallel.
                marker=digest(data['consent'])
                if s.get(OAuthGrant,marker): return error('invalid_request')
                from sqlalchemy.exc import IntegrityError
                try:
                    with s.begin_nested():
                        s.add(OAuthGrant(digest=marker,kind='consent',client_id=params['client_id'],session_id=sid,redirect_uri=client.redirect_uri,challenge=params['code_challenge'],expires=int(time.time())+180)); s.flush()
                except IntegrityError: return error('invalid_request')
                if approved:
                    s.add(OAuthGrant(digest=digest(code),kind='code',client_id=params['client_id'],session_id=sid,redirect_uri=client.redirect_uri,challenge=params['code_challenge'],expires=int(time.time())+60))
            if not approved:
                return redirect(client.redirect_uri,error='access_denied',state=params['state'])
            return redirect(client.redirect_uri,code=code,state=params['state'])
        @self.router.post('/token')
        async def token(request:Request):
            limited(request)
            try: data=await form(request)
            except (ValueError,UnicodeError): return error('invalid_request')
            if data.get('grant_type') not in ('authorization_code','refresh_token'): return error('unsupported_grant_type')
            authenticated=client_auth(request,data,self.clients)
            if authenticated is None: return invalid_client()
            client_id,client=authenticated
            if data['grant_type']=='refresh_token':
                if set(data)-{'grant_type','client_id','refresh_token','scope'} or data.get('scope','profile:read')!='profile:read':
                    return error('invalid_request')
                with self.db.transaction() as s:
                    result=_rotate(s,client_id,client,data.get('refresh_token',''),int(time.time()))
                return JSONResponse(result,headers=SAFE) if result else error('invalid_grant')
            verifier=data.get('code_verifier',''); code=data.get('code','')
            if not client or data.get('redirect_uri')!=client.redirect_uri or not VERIFIER.fullmatch(verifier) or not code or len(code)>256: return error('invalid_grant')
            with self.db.transaction() as s:
                row=s.get(OAuthGrant,digest(code)); now=int(time.time())
                if not row or row.kind!='code' or row.expires<=now or row.client_id!=client_id or row.redirect_uri!=client.redirect_uri or not hmac.compare_digest(row.challenge,pkce(verifier)): return error('invalid_grant')
                session=s.get(BrowserSession,row.session_id)
                if not session or session.expires<=now: return error('invalid_grant')
                sid=row.session_id
                if s.execute(delete(OAuthGrant).where(OAuthGrant.digest==digest(code),OAuthGrant.kind=='code',OAuthGrant.expires>now)).rowcount!=1: return error('invalid_grant')
                refresh=isinstance(client,ConfidentialClient) and client.refresh_enabled
                family=secrets.token_hex(16) if refresh else ''
                if refresh:
                    s.add(OAuthGrant(digest=_family_digest(family),kind='family',client_id=client_id,
                                     session_id=sid,redirect_uri=client.redirect_uri,challenge=family,expires=session.expires))
                result=_issue_tokens(s,client_id,client,sid,now,session.expires,family,refresh)
            return JSONResponse(result,headers=SAFE)
        @self.router.get('/profile')
        def profile(request:Request):
            value=request.headers.get('authorization',''); scheme,_,raw=value.partition(' ')
            if scheme.lower()!='bearer' or not raw or len(raw)>256: return error('invalid_token',401)
            with self.db.transaction() as s:
                row=s.get(OAuthGrant,digest(raw)); now=int(time.time())
                if not row or row.kind!='access' or row.expires<=now or row.client_id not in self.clients: return error('invalid_token',401)
                session=s.get(BrowserSession,row.session_id)
                if not session or session.expires<=now: return error('invalid_token',401)
                return JSONResponse({'user_id':session.user_id,'scope':'profile:read'},headers=SAFE)
        @self.router.post('/revoke')
        async def revoke(request:Request):
            limited(request)
            try: data=await form(request)
            except (ValueError,UnicodeError): return error('invalid_request')
            authenticated=client_auth(request,data,self.clients)
            if authenticated is None: return invalid_client()
            client_id,client=authenticated
            if not data.get('token') or len(data['token'])>256: return error('invalid_request')
            with self.db.transaction() as s:
                raw=data['token']
                if REFRESH.fullmatch(raw):
                    row=_lock_family(s,client_id,client,raw,int(time.time()))
                    if row is not None: _revoke_family(s,client_id,row.challenge)
                else:
                    s.execute(delete(OAuthGrant).where(OAuthGrant.digest==digest(raw),OAuthGrant.kind=='access',OAuthGrant.client_id==client_id))
            return JSONResponse({},headers=SAFE)
    def prune(self):
        with self.db.transaction() as s: return s.execute(delete(OAuthGrant).where(OAuthGrant.expires<=int(time.time()))).rowcount
