"""Explicit lifecycle operations for the local notification outbox."""
import time
from .cli_backup_outbox import connection

STATES=("pending","failed","delivered","dead_letter","cancelled")

def queue_status(directory):
    with connection(directory) as db:
        counts={state:0 for state in STATES}
        for row in db.execute("SELECT status,count(*) AS total FROM notifications GROUP BY status"):
            counts[row["status"]]=row["total"]
        return [{"status":state,"count":count} for state,count in counts.items()]

def dead_letters(directory,*,limit=100,max_runs=5):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Limit must be 1 to 1000")
    if type(max_runs) is not int or not 1<=max_runs<=20:raise ValueError("Max runs must be 1 to 20")
    with connection(directory) as db:
        return [dict(row) for row in db.execute("""SELECT id,channel,status,runs,created,updated FROM notifications
            WHERE status='dead_letter' OR (status='failed' AND runs>=?) ORDER BY id DESC LIMIT ?""",(max_runs,limit))]

def transition(directory,identifier,action,*,confirmed=False):
    if not confirmed:raise ValueError("Notification lifecycle changes require --yes")
    if type(identifier) is not int or identifier<1:raise ValueError("Invalid notification ID")
    allowed={"cancel":("pending","failed","dead_letter"),"requeue":("failed","dead_letter","cancelled")}
    if action not in allowed:raise ValueError("Unsupported lifecycle action")
    with connection(directory) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM notifications WHERE id=?",(identifier,)).fetchone()
            if row is None or row["status"] not in allowed[action]:
                raise ValueError("Notification does not exist or cannot transition")
            status="cancelled"
            runs=row["runs"]
            if action=="requeue":
                duplicate=db.execute("""SELECT id FROM notifications WHERE id<>? AND fingerprint=? AND channel=?
                    AND status IN ('pending','failed','dead_letter') LIMIT 1""",(identifier,row["fingerprint"],row["channel"])).fetchone()
                if duplicate:raise ValueError("Another unresolved notification has the same fingerprint")
                status="pending"
                runs=0
            db.execute("UPDATE notifications SET status=?,runs=?,updated=? WHERE id=?",(status,runs,int(time.time()),identifier))
            return [{"id":identifier,"channel":row["channel"],"status":status,"runs":runs}]

def maintenance_preview(directory,*,days=30,limit=100,now=None):
    if type(days) is not int or not 1<=days<=36500:raise ValueError("Retention days must be 1 to 36500")
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Limit must be 1 to 1000")
    cutoff=int(time.time() if now is None else now)-days*86400
    with connection(directory) as db:
        return [dict(row) for row in db.execute("""SELECT id,channel,status,runs,created,updated FROM notifications
            WHERE status IN ('delivered','cancelled') AND updated<? ORDER BY updated,id LIMIT ?""",(cutoff,limit))]
