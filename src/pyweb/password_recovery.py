"""Password recovery endpoints with explicit mail delivery and expiring one-use tokens."""
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage
from urllib.parse import urlsplit, urlencode
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from .services import RateLimiter

logger = logging.getLogger(__name__)


class ForgotPassword(BaseModel):
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class ResetPassword(BaseModel):
    token: str = Field(min_length=32, max_length=128)
    password: str = Field(min_length=12, max_length=256)


def smtp_delivery_from_env(*, purpose="reset-password"):
    if purpose=="account":
        reset=smtp_delivery_from_env()
        verify=smtp_delivery_from_env(purpose="verify-email")
        if not reset and not verify:return None
        def account_delivery(email,action,token):
            sender={"reset-password":reset,"verify-email":verify}.get(action)
            if sender is None:raise ValueError("Mail purpose not configured")
            sender(email,token)
        return account_delivery
    if purpose not in ("reset-password","verify-email"):raise ValueError("Invalid mail purpose")
    host = os.getenv("MAIL_HOST")
    sender = os.getenv("MAIL_FROM_ADDRESS")
    url = os.getenv("PASSWORD_RESET_URL" if purpose=="reset-password" else "EMAIL_VERIFICATION_URL")
    if purpose=="verify-email" and not url:return None
    if not any((host, sender, url)):
        return None
    if not all((host, sender, url)):
        raise ValueError("Configure MAIL_HOST, MAIL_FROM_ADDRESS and PASSWORD_RESET_URL together")
    parsed = urlsplit(url)
    local = os.getenv("APP_ENV", "local") == "local"
    if not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or (parsed.scheme != "https" and not (local and parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1"))):
        raise ValueError("Invalid password reset URL")
    port = int(os.getenv("MAIL_PORT", "587"))
    mode = os.getenv("MAIL_ENCRYPTION", "starttls").lower()
    if mode not in ("starttls", "ssl", "none") or (mode == "none" and not local):
        raise ValueError("Invalid SMTP encryption")
    username = os.getenv("MAIL_USERNAME")
    password = os.getenv("MAIL_PASSWORD")
    if bool(username) != bool(password) or (username and mode == "none"):
        raise ValueError("Invalid SMTP authentication configuration")

    def deliver(email, token):
        # Fragment keeps the reset secret out of HTTP request URLs and access logs.
        link = url + "#" + urlencode({"token": token})
        message = EmailMessage()
        message["From"] = sender
        message["To"] = email
        message["Subject"] = "Reset your password" if purpose=="reset-password" else "Verify your email address"
        message.set_content(("A password reset was requested for your account." if purpose=="reset-password" else "Verify your email address.") + "\n\n" + link + "\n\nThis link expires in 15 minutes. Ignore this email if you did not request it.")
        context = ssl.create_default_context()
        connection = smtplib.SMTP_SSL(host, port, timeout=10, context=context) if mode == "ssl" else smtplib.SMTP(host, port, timeout=10)
        with connection as smtp:
            if mode == "starttls":
                smtp.starttls(context=context)
            if username:
                smtp.login(username, password)
            smtp.send_message(message)
    return deliver


def password_recovery_router(auth, deliver=None):
    from .auth import User
    router = APIRouter(prefix="/auth/password", tags=["auth"])
    limiter = RateLimiter(5, 60)

    def limited(request: Request):
        if not limiter.allow(request.client.host if request.client else "unknown"):
            raise HTTPException(429, "Too many attempts")

    @router.get("/status")
    def status(response: Response):
        response.headers["Cache-Control"] = "no-store"
        return {"enabled": callable(deliver)}

    @router.post("/forgot", status_code=202, dependencies=[Depends(limited)])
    def forgot(data: ForgotPassword, response: Response):
        response.headers["Cache-Control"] = "no-store"
        if not callable(deliver):
            raise HTTPException(503, "Password recovery is not configured")
        with auth.db.transaction() as session:
            user = User.query(session).where("email", data.email.casefold()).first()
            account = (user.id, user.email) if user else None
        if account:
            token = auth.accounts.issue(account[0], "reset-password", ttl=900)
            try:
                deliver(account[1], token)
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
