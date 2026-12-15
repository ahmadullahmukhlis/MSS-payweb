"""Opt-in OAuth client for Google OIDC and GitHub. Not an OAuth authorization server."""
import base64, hashlib, hmac, secrets, time, re
from dataclasses import dataclass, field
from urllib.parse import urlencode, urlsplit
import httpx
import jwt
from sqlalchemy import String, Integer, ForeignKey, UniqueConstraint, delete, select
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.exc import IntegrityError
from fastapi import APIRouter, HTTPException, Request, Response, Depends
from fastapi.responses import RedirectResponse
from .database import Model
from .security import digest
from .accounts import AccountState
from .auth import User

class SocialAttempt(Model):
    __tablename__ = 'social_attempts'
    state_digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    browser_digest: Mapped[str] = mapped_column(String(64))
    provider: Mapped[str] = mapped_column(String(32))
    verifier: Mapped[str] = mapped_column(String(128))
    nonce: Mapped[str] = mapped_column(String(128))
    expires: Mapped[int] = mapped_column(Integer, index=True)

class SocialIdentity(Model):
    __tablename__ = 'social_identities'
    provider: Mapped[str] = mapped_column(String(32), primary_key=True)
    subject: Mapped[str] = mapped_column(String(255), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    __table_args__ = (UniqueConstraint('provider','user_id'),)

@dataclass(frozen=True)
class SocialConfig:
    client_id: str
    client_secret: str = field(repr=False)
    callback: str
    def __post_init__(self):
        url=urlsplit(self.callback)
        if not self.client_id or not self.client_secret or not url.hostname or url.username or url.password or url.fragment or url.query:
            raise ValueError('Invalid OAuth configuration')
        if url.scheme != 'https' and not (url.scheme=='http' and url.hostname in ('localhost','127.0.0.1','::1')):
            raise ValueError('OAuth callback requires HTTPS outside localhost')

class SocialLogin:
    nonce_providers=frozenset({'google'})
    non_pkce_providers=frozenset()
    endpoints = {
        'google': ('https://accounts.google.com/o/oauth2/v2/auth','https://oauth2.googleapis.com/token','openid email profile'),
        'github': ('https://github.com/login/oauth/authorize','https://github.com/login/oauth/access_token','read:user user:email'),
    }
    def __init__(self, auth, providers, *, http=None):
        self.auth=auth; self.db=auth.db; self.providers=dict(providers)
        if not self.providers.keys() <= self.endpoints.keys(): raise ValueError('Unknown social provider')
        self.http=http or httpx.Client(timeout=10,follow_redirects=False)
        self.router=APIRouter(prefix='/auth/social',tags=['social auth'])
        def limited(request:Request):
            if not auth.limiter.allow('social:'+ (request.client.host if request.client else 'unknown')): raise HTTPException(429,'Too many attempts')
        @self.router.get('/{provider}/start',dependencies=[Depends(limited)])
        def start(provider:str):
            conf=self.config(provider); state=secrets.token_urlsafe(32); browser=secrets.token_urlsafe(32); verifier=secrets.token_urlsafe(64); nonce=secrets.token_urlsafe(32)
            with self.db.transaction() as s:
                cutoff=int(time.time())
                expired=list(s.scalars(select(SocialAttempt.state_digest).where(SocialAttempt.expires<=cutoff).order_by(SocialAttempt.state_digest).limit(100)))
                if expired:
                    s.execute(delete(SocialAttempt).where(SocialAttempt.state_digest.in_(expired),SocialAttempt.expires<=cutoff))
                s.add(SocialAttempt(state_digest=digest(state),browser_digest=digest(browser),provider=provider,verifier=verifier,nonce=nonce,expires=int(time.time())+600))
            params={'client_id':conf.client_id,'redirect_uri':conf.callback,'response_type':'code','scope':self.endpoints[provider][2],'state':state,'code_challenge':base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode(),'code_challenge_method':'S256'}
            if provider in self.non_pkce_providers:
                params.pop('code_challenge'); params.pop('code_challenge_method')
            if provider in self.nonce_providers: params['nonce']=nonce
            res=RedirectResponse(self.endpoints[provider][0]+'?'+urlencode(params),status_code=302)
            res.set_cookie('pyweb_social_flow',browser,httponly=True,secure=auth.sessions.secure,samesite='lax',max_age=600,path='/')
            res.headers['Cache-Control']='no-store'; res.headers['Referrer-Policy']='no-referrer'
            return res
        @self.router.get('/{provider}/callback',dependencies=[Depends(limited)])
        def callback(provider:str,request:Request,response:Response,state:str='',code:str='',error:str=''):
            conf=self.config(provider)
            if error or not code or len(code)>4096: raise HTTPException(400,'Authorization not completed')
            if not re.fullmatch(r'[A-Za-z0-9_-]{43}',state): raise HTTPException(400,'Invalid OAuth state')
            browser=request.cookies.get('pyweb_social_flow','')
            if not re.fullmatch(r'[A-Za-z0-9_-]{43}',browser):raise HTTPException(400,'Invalid OAuth state')
            with self.db.transaction() as s:
                attempt=s.get(SocialAttempt,digest(state))
                if not attempt or attempt.provider!=provider or attempt.expires<=time.time() or not hmac.compare_digest(attempt.browser_digest,digest(browser)):
                    raise HTTPException(400,'Invalid OAuth state')
                verifier,nonce=attempt.verifier,attempt.nonce
                if s.execute(delete(SocialAttempt).where(SocialAttempt.state_digest==attempt.state_digest,SocialAttempt.expires>int(time.time()))).rowcount!=1: raise HTTPException(400,'Invalid OAuth state')
            try:
                subject,email=self.profile(provider,conf,code,verifier,nonce)
                with self.db.transaction() as s:
                    identity=s.get(SocialIdentity,(provider,subject))
                    if identity:
                        user=s.get(User,identity.user_id)
                        if user is None: raise HTTPException(401,'Account unavailable')
                        account=s.get(AccountState,user.id)
                        if account and account.mfa_secret: raise HTTPException(403,'Sign in with password and MFA')
                    else:
                        if User.query(s).where('email',email).first(): raise HTTPException(409,'Existing account requires explicit linking; automatic linking is disabled')
                        user=User.create(s,email=email,password_hash=auth.hasher.hash(secrets.token_urlsafe(48)))
                        s.add(SocialIdentity(provider=provider,subject=subject,user_id=user.id)); auth.accounts.state(s,user.id).verified=1
                    csrf=auth.sessions.create(s,user.id,response,request.cookies.get(auth.sessions.cookie))
                response.delete_cookie('pyweb_social_flow',path='/',secure=auth.sessions.secure,httponly=True,samesite='lax')
                response.headers['Referrer-Policy']='no-referrer'; response.headers['Cache-Control']='no-store'
                return {'csrf_token':csrf,'user':{'id':user.id,'email':user.email}}
            except IntegrityError: raise HTTPException(409,'Account conflict') from None
            except (httpx.HTTPError,jwt.PyJWTError,ValueError,KeyError,TypeError): raise HTTPException(401,'Social authentication failed') from None
    def config(self,provider):
        if provider not in self.providers: raise HTTPException(404,'Social provider not enabled')
        return self.providers[provider]
    def profile(self,provider,conf,code,verifier,nonce):
        r=self.http.post(self.endpoints[provider][1],data={'client_id':conf.client_id,'client_secret':conf.client_secret,'code':code,'code_verifier':verifier,'redirect_uri':conf.callback,'grant_type':'authorization_code'},headers={'Accept':'application/json'},follow_redirects=False); r.raise_for_status(); tokens=r.json()
        if not isinstance(tokens,dict):raise ValueError('Invalid token response')
        if provider=='google':
            claims=self.google_claims(tokens['id_token'],conf,nonce)
            subject,email=claims['sub'],claims['email']
            if claims.get('email_verified') is not True: raise ValueError('Unverified email')
        elif provider=='github':
            access=tokens.get('access_token')
            if not isinstance(access,str) or not re.fullmatch(r'[A-Za-z0-9._~+/-]{1,4096}={0,2}',access):
                raise ValueError('Invalid access token')
            if 'token_type' in tokens and str(tokens['token_type']).lower()!='bearer':
                raise ValueError('Invalid token type')
            headers={'Authorization':'Bearer '+access,'Accept':'application/vnd.github+json'}
            profile=self.http.get('https://api.github.com/user',headers=headers,follow_redirects=False); profile.raise_for_status()
            emails=self.http.get('https://api.github.com/user/emails',headers=headers,params={'per_page':100},follow_redirects=False); emails.raise_for_status()
            row,addresses=profile.json(),emails.json()
            if not isinstance(row,dict) or not isinstance(addresses,list) or len(addresses)>100 or emails.links.get('next'):
                raise ValueError('Incomplete provider profile')
            ident=row.get('id')
            if type(ident) is not int or ident<=0: raise ValueError('Invalid subject')
            primary=[e.get('email') for e in addresses if isinstance(e,dict) and e.get('verified') is True and e.get('primary') is True]
            if len(primary)!=1:raise ValueError('Verified primary email required')
            subject,email=str(ident),primary[0]
        else:raise ValueError('Unknown provider')
        if not isinstance(subject,str) or not 1<=len(subject)<=255 or not isinstance(email,str) or not 3<=len(email)<=254 or '@' not in email or any(c.isspace() for c in email): raise ValueError('Invalid profile')
        return subject,email.casefold()
    def google_claims(self,token,conf,nonce):
        header=jwt.get_unverified_header(token)
        if header.get('alg')!='RS256' or not header.get('kid'): raise ValueError('Invalid token header')
        keys=self.http.get('https://www.googleapis.com/oauth2/v3/certs',follow_redirects=False); keys.raise_for_status()
        document=keys.json()
        if not isinstance(document,dict) or not isinstance(document.get('keys'),list) or len(document['keys'])>64:
            raise ValueError('Invalid signing keys')
        matches=[k for k in document['keys'] if isinstance(k,dict) and k.get('kid')==header['kid'] and k.get('kty')=='RSA' and k.get('alg','RS256')=='RS256' and k.get('use','sig')=='sig']
        if len(matches)!=1:raise ValueError('Unknown signing key')
        key=matches[0]
        claims=jwt.decode(token,jwt.PyJWK.from_dict(key,algorithm='RS256').key,algorithms=['RS256'],audience=conf.client_id,issuer=['https://accounts.google.com','accounts.google.com'],options={'require':['exp','iat','iss','aud','sub','nonce']})
        if not isinstance(claims['nonce'],str) or not hmac.compare_digest(claims['nonce'],nonce): raise ValueError('Invalid nonce')
        if (isinstance(claims['aud'],list) and len(claims['aud'])>1 or 'azp' in claims) and claims.get('azp')!=conf.client_id: raise ValueError('Invalid authorized party')
        return claims
