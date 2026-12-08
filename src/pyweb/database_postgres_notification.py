from sqlalchemy import text
import json,re

def notify(session,channel,payload):
    if not isinstance(channel,str) or not re.fullmatch("[a-zA-Z_][a-zA-Z0-9_]{0,62}",channel):raise ValueError("Invalid channel")
    raw=json.dumps(payload,allow_nan=False,separators=(",",":"))
    if len(raw.encode())>7900:raise ValueError("Notification too large")
    if not session.in_transaction():raise RuntimeError("Transaction required")
    if session.get_bind().dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    session.execute(text("SELECT pg_notify(:channel,:payload)"),{"channel":channel,"payload":raw})
