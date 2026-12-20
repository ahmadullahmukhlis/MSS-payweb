"""Explicit operator-configured alert delivery over authenticated TLS."""
import json
import os
import smtplib
import ssl
import time
from email.message import EmailMessage
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler, HTTPSHandler, ProxyHandler
from urllib.error import HTTPError

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def webhook_sender(env):
    url=env.get("PYWEB_BACKUP_WEBHOOK_URL","")
    try:
        parsed=urlsplit(url)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
            raise ValueError
        parsed.port
    except ValueError:
        raise ValueError("Configure an explicit HTTPS backup webhook URL") from None
    token=env.get("PYWEB_BACKUP_WEBHOOK_TOKEN","")
    if "\r" in token or "\n" in token:
        raise ValueError("Invalid webhook token")
    opener=build_opener(ProxyHandler({}),NoRedirect(),HTTPSHandler(context=ssl.create_default_context()))
    def send(alerts):
        headers={"Content-Type":"application/json"}
        if token:headers["Authorization"]="Bearer "+token
        request=Request(url,data=json.dumps({"alerts":alerts}).encode(),headers=headers,method="POST")
        with opener.open(request,timeout=10) as response:
            if not 200<=response.status<300:raise ValueError("Webhook rejected alert")
    return send

def email_sender(env):
    host=env.get("PYWEB_BACKUP_SMTP_HOST","")
    sender=env.get("PYWEB_BACKUP_SMTP_FROM","")
    recipient=env.get("PYWEB_BACKUP_SMTP_TO","")
    username=env.get("PYWEB_BACKUP_SMTP_USER","")
    password=env.get("PYWEB_BACKUP_SMTP_PASSWORD","")
    if not host or not sender or not recipient or any(c in sender+recipient for c in "\r\n"):
        raise ValueError("Configure SMTP host, sender and recipient")
    if bool(username)!=bool(password):
        raise ValueError("Configure both SMTP username and password")
    try:port=int(env.get("PYWEB_BACKUP_SMTP_PORT","465"))
    except ValueError:raise ValueError("Invalid SMTP port") from None
    if not 1<=port<=65535:raise ValueError("Invalid SMTP port")
    def send(alerts):
        message=EmailMessage()
        message["From"]=sender
        message["To"]=recipient
        message["Subject"]="MSS PayWeb backup alerts"
        message.set_content("\n".join(a["code"]+": "+a["message"] for a in alerts))
        with smtplib.SMTP_SSL(host,port,timeout=10,context=ssl.create_default_context()) as client:
            if username:client.login(username,password)
            refused=client.send_message(message)
            if refused:raise ValueError("SMTP recipient refused")
    return send

def deliver_alerts(alerts,channels,*,attempts=3,env=None,sleep=time.sleep):
    if type(attempts) is not int or not 1<=attempts<=5:
        raise ValueError("Delivery attempts must be 1 to 5")
    env=os.environ if env is None else env
    if not alerts:return []
    factories={"email":email_sender,"webhook":webhook_sender}
    results=[]
    for channel in dict.fromkeys(channels):
        if channel not in factories:raise ValueError("Unsupported backup alert channel")
        try:send=factories[channel](env)
        except Exception:
            results.append({"channel":channel,"status":"failed","attempts":0})
            continue
        for index in range(1,attempts+1):
            try:
                send(alerts)
            except Exception as exc:
                permanent=isinstance(exc,(ValueError,smtplib.SMTPAuthenticationError,smtplib.SMTPRecipientsRefused)) or (isinstance(exc,HTTPError) and 400<=exc.code<500 and exc.code not in (408,429))
                if permanent or index==attempts:
                    results.append({"channel":channel,"status":"failed","attempts":index})
                    break
                sleep(min(2**(index-1),8))
            else:
                results.append({"channel":channel,"status":"delivered","attempts":index})
                break
    return results
