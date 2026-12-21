"""Local durable notification outbox with bounded retry and cooldown deduplication."""
import hashlib
import json
import os
import sqlite3
import sys
import time
from contextlib import contextmanager
from .cli_backup_bundle import _private_directory
from .cli_backup_delivery import deliver_alerts

@contextmanager
def connection(directory):
    directory=_private_directory(directory)
    path=directory/"outbox.sqlite3"
    try:
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        os.close(fd)
    except FileExistsError:
        if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
            raise ValueError("Expected private outbox database")
    db=sqlite3.connect(path,timeout=5)
    db.row_factory=sqlite3.Row
    try:
        db.execute("""CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY, fingerprint TEXT NOT NULL, channel TEXT NOT NULL,
            payload TEXT NOT NULL, created INTEGER NOT NULL, updated INTEGER NOT NULL,
            status TEXT NOT NULL, runs INTEGER NOT NULL DEFAULT 0)""")
        db.execute("CREATE INDEX IF NOT EXISTS outbox_lookup ON notifications(fingerprint,channel,updated)")
        db.commit()
        yield db
    finally:db.close()

def enqueue(directory,alerts,channels,*,cooldown_hours=24,now=None):
    if type(cooldown_hours) is not int or not 1<=cooldown_hours<=720:
        raise ValueError("Cooldown must be 1 to 720 hours")
    if not alerts:return []
    now=int(time.time() if now is None else now)
    payload=json.dumps(sorted(alerts,key=lambda a:a["code"]),sort_keys=True,separators=(",",":"))
    fingerprint=hashlib.sha256(payload.encode()).hexdigest()
    results=[]
    with connection(directory) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            for channel in dict.fromkeys(channels):
                if channel not in ("email","webhook"):raise ValueError("Unsupported notification channel")
                row=db.execute("""SELECT id FROM notifications WHERE fingerprint=? AND channel=?
                    AND (status='pending' OR (status='delivered' AND updated>=?))
                    ORDER BY id DESC LIMIT 1""",(fingerprint,channel,now-cooldown_hours*3600)).fetchone()
                if row:
                    results.append({"id":row["id"],"channel":channel,"status":"suppressed"})
                    continue
                # A failed item remains retryable; do not spawn another copy.
                row=db.execute("""SELECT id FROM notifications WHERE fingerprint=? AND channel=?
                    AND status IN ('failed','dead_letter') ORDER BY id DESC LIMIT 1""",(fingerprint,channel)).fetchone()
                if row:
                    results.append({"id":row["id"],"channel":channel,"status":"retry_required"})
                    continue
                cursor=db.execute("INSERT INTO notifications(fingerprint,channel,payload,created,updated,status) VALUES (?,?,?,?,?,'pending')",(fingerprint,channel,payload,now,now))
                results.append({"id":cursor.lastrowid,"channel":channel,"status":"queued"})
    return results

def process(directory,*,limit=10,attempts=3,retry_failed=False,max_runs=5):
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Limit must be 1 to 100")
    if type(max_runs) is not int or not 1<=max_runs<=20:raise ValueError("Max runs must be 1 to 20")
    if type(attempts) is not int or not 1<=attempts<=5:raise ValueError("Attempts must be 1 to 5")
    results=[]
    with connection(directory) as db:
        states=("pending","failed") if retry_failed else ("pending","pending")
        ids=[r["id"] for r in db.execute("SELECT id FROM notifications WHERE status IN (?,?) AND runs<? ORDER BY id LIMIT ?",(*states,max_runs,limit))]
        for identifier in ids:
            # Hold the writer transaction while delivering to prevent concurrent
            # workers sending the same item. Crash after remote acceptance can duplicate.
            with db:
                db.execute("BEGIN IMMEDIATE")
                row=db.execute("SELECT * FROM notifications WHERE id=? AND status IN (?,?) AND runs<?",(identifier,*states,max_runs)).fetchone()
                if row is None:continue
                data=json.loads(row["payload"])
                result=deliver_alerts(data,[row["channel"]],attempts=attempts)[0]
                status=result["status"]
                if status=="failed" and row["runs"]+1>=max_runs:status="dead_letter"
                db.execute("UPDATE notifications SET status=?,runs=runs+1,updated=? WHERE id=?",(status,int(time.time()),identifier))
                results.append({"id":identifier,"channel":row["channel"],"status":status,"runs":row["runs"]+1})
    return results

def history(directory,*,limit=100):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Limit must be 1 to 1000")
    with connection(directory) as db:
        return [dict(row) for row in db.execute("SELECT id,channel,status,runs,created,updated FROM notifications ORDER BY id DESC LIMIT ?",(limit,))]

def show_outbox(result,*,as_json=False,stream=None):
    stream=sys.stdout if stream is None else stream
    if as_json:print(json.dumps(result),file=stream)
    else:
        print("MSS PayWeb · Notification outbox",file=stream)
        for row in result:print(json.dumps(row),file=stream)
    return int(any(row["status"] in ("failed","dead_letter") for row in result))
