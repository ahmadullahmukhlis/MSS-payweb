"""Password recovery endpoints with explicit mail delivery and expiring one-use tokens."""
import logging
import hashlib
import os
import smtplib
import ssl
import re
from email.headerregistry import Address
from email.message import EmailMessage
from urllib.parse import urlsplit, urlencode
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, ConfigDict
from .services import RateLimiter

logger = logging.getLogger(__name__)


class ForgotPassword(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class ResetPassword(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    token: str = Field(min_length=43, max_length=43, pattern=r"^[A-Za-z0-9_-]+$")
    password: str = Field(min_length=12, max_length=256)


def single_mailbox(value):
    if not isinstance(value,str) or not 3<=len(value)<=254 or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Invalid mailbox")
    try:address=Address(addr_spec=value)
    except (ValueError,TypeError):raise ValueError("Invalid mailbox") from None
    if not address.username or not address.domain or address.addr_spec!=value:
        raise ValueError("Invalid mailbox")
    return value

def account_mail_available(deliver,purpose):
    if not callable(deliver):return False
    purposes=getattr(deliver,"account_mail_purposes",None)
    return purposes is None or purpose in purposes

def smtp_delivery_from_env(*, purpose="reset-password"):
    if purpose=="account":
        reset=smtp_delivery_from_env()
        verify=smtp_delivery_from_env(purpose="verify-email")
        if not reset and not verify:return None
        def account_delivery(email,action,token):
            sender={"reset-password":reset,"verify-email":verify}.get(action)
            if sender is None:raise ValueError("Mail purpose not configured")
            sender(email,token)
        account_delivery.account_mail_purposes=frozenset(name for name,callback in (("reset-password",reset),("verify-email",verify)) if callback is not None)
        return account_delivery
    if purpose not in ("reset-password","verify-email","team-invitation"):raise ValueError("Invalid mail purpose")
    host = os.getenv("MAIL_HOST")
    sender = os.getenv("MAIL_FROM_ADDRESS")
    url_key = {"reset-password":"PASSWORD_RESET_URL","verify-email":"EMAIL_VERIFICATION_URL","team-invitation":"TEAM_INVITATION_URL"}[purpose]
    url = os.getenv(url_key)
    if not url and (purpose!="reset-password" or os.getenv("EMAIL_VERIFICATION_URL") or os.getenv("TEAM_INVITATION_URL")):return None
    if not any((host, sender, url)):
        return None
    if not all((host, sender, url)):
        raise ValueError("Configure MAIL_HOST, MAIL_FROM_ADDRESS and "+url_key+" together")
    if len(url)>2048 or any(c.isspace() or ord(c)<32 or ord(c)==127 or c=="\\" for c in url) or "?" in url or "#" in url:
        raise ValueError("Invalid account action URL")
    parsed = urlsplit(url)
    if parsed.port==0 or parsed.netloc.endswith(":"):raise ValueError("Invalid action URL port")
    single_mailbox(sender)
    if not 1<=len(host)<=253 or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in host):raise ValueError("Invalid SMTP host")
    local = os.getenv("APP_ENV", "local") == "local"
    if not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or (parsed.scheme != "https" and not (local and parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1"))):
        raise ValueError("Invalid password reset URL" if purpose=="reset-password" else "Invalid account action URL")
    raw_port=os.getenv("MAIL_PORT","587")
    if not re.fullmatch(r"[0-9]{1,5}",raw_port) or not 1<=int(raw_port)<=65535:raise ValueError("Invalid SMTP port")
    port=int(raw_port)
    mode = os.getenv("MAIL_ENCRYPTION", "starttls").lower()
    if mode not in ("starttls", "ssl", "none") or (mode == "none" and not local):
        raise ValueError("Invalid SMTP encryption")
    username = os.getenv("MAIL_USERNAME")
    password = os.getenv("MAIL_PASSWORD")
    if bool(username) != bool(password) or (username and mode == "none"):
        raise ValueError("Invalid SMTP authentication configuration")

    def deliver(email, token):
        single_mailbox(email)
        if not isinstance(token,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",token):raise ValueError("Invalid action token")
        # Fragment keeps the reset secret out of HTTP request URLs and access logs.
        fragment={"invitation":token} if purpose=="team-invitation" else {"token":token}
        if purpose=="verify-email":fragment["action"]="verify-email"
        link = url + "#" + urlencode(fragment)
        if purpose=="team-invitation":
            link += "\n\nInvitation token: " + token
        message = EmailMessage()
        message["From"] = sender
        message["To"] = email
        subjects = {"reset-password":"Reset your password","verify-email":"Verify your email address","team-invitation":"You have been invited to a team"}
        bodies = {"reset-password":"A password reset was requested for your account.","verify-email":"Verify your email address.","team-invitation":"Sign in with the invited email address to accept your team invitation."}
        lifetime = "24 hours" if purpose=="team-invitation" else "15 minutes"
        message["Subject"] = subjects[purpose]
        message.set_content(bodies[purpose] + "\n\n" + link + "\n\nThis link expires in " + lifetime + ". Ignore this email if you did not expect it.")
        context = ssl.create_default_context()
        connection = smtplib.SMTP_SSL(host, port, timeout=10, context=context) if mode == "ssl" else smtplib.SMTP(host, port, timeout=10)
        with connection as smtp:
            if mode == "starttls":
                smtp.starttls(context=context)
            if username:
                smtp.login(username, password)
            smtp.send_message(message)
    return deliver


def password_recovery_router(auth, deliver=None, *, limiter=None, account_limiter=None):
    from .auth import User
    from .fortify import AccountRoute
    router = APIRouter(prefix="/auth/password", tags=["auth"], route_class=AccountRoute)
    local_limiter = RateLimiter(5, 60) if limiter is None else limiter
    local_account = RateLimiter(5, 60) if account_limiter is None else account_limiter

    def limited(request: Request):
        # Resolve at request time so the generated starter's shared admission
        # setup applies even when this router was mounted before Fortify.
        backend=limiter if limiter is not None else getattr(auth,"limiter",local_limiter)
        key="password-recovery:"+ (request.client.host if request.client else "unknown")
        if backend.allow(key) is True:return
        headers={}
        retry=getattr(backend,"retry_after",None)
        if callable(retry):
            seconds=retry(key)
            if type(seconds) is int and seconds>0:headers["Retry-After"]=str(seconds)
        raise HTTPException(429,"Too many attempts",headers=headers)

    @router.get("/status")
    def status(response: Response):
        response.headers["Cache-Control"] = "no-store"
        return {"enabled": callable(deliver)}

    @router.post("/forgot", status_code=202, dependencies=[Depends(limited)])
    def forgot(data: ForgotPassword, response: Response):
        response.headers["Cache-Control"] = "no-store"
        if not callable(deliver):
            raise HTTPException(503, "Password recovery is not configured")
        backend=account_limiter if account_limiter is not None else getattr(auth,"account_limiter",local_account)
        key="account:reset:"+hashlib.sha256(data.email.casefold().encode()).hexdigest()
        if backend.allow(key) is not True:
            return {"message": "If eligible, the account will receive recovery instructions."}
        issued = auth.accounts.issue_reset_for_email(data.email)
        if issued:
            email,token=issued
            try:
                from .orm_tools import sync_call
                sync_call(deliver,email,token)
            except Exception:
                # Never log tokens, recipients or SMTP credentials.
                logger.warning("Password reset delivery failed")
        return {"message": "If eligible, the account will receive recovery instructions."}

    @router.post("/reset", dependencies=[Depends(limited)])
    def reset(data: ResetPassword, response: Response):
        response.headers["Cache-Control"] = "no-store"
        try:
            auth.accounts.reset_password(data.token, data.password)
        except ValueError:
            raise HTTPException(422, "Invalid or expired reset token") from None
        return {"message": "Password reset successfully"}

    return router
