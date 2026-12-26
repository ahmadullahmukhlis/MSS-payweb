"""Apply persisted preferences and application policy before atomic database delivery."""
from datetime import datetime,timezone
from .database_notifications import DatabaseNotifications
from .notification_preference_policy import NotificationPreferences
from .orm_tools import sync_call
from .http_json_body_strict import decode_strict_json

class PreferredDatabaseDelivery:
    def __init__(self,service,*,preferences_for,policy_for,authorize):
        if not isinstance(service,DatabaseNotifications) or not all(callable(v) for v in (preferences_for,policy_for,authorize)):
            raise TypeError("Explicit delivery callbacks required")
        self.service=service
        self.preferences_for=preferences_for
        self.policy_for=policy_for
        self.authorize=authorize

    def _plan(self,entries,actor,created):
        if actor is None:raise PermissionError("Delivery denied")
        if not isinstance(entries,(tuple,list)) or not 1<=len(entries)<=100:raise ValueError("Invalid delivery batch")
        now=datetime.now(timezone.utc) if created is None else created
        self.service.read_state.timestamp(now)
        seen=set();rows=[];total=0
        for item in entries:
            if not isinstance(item,(tuple,list)) or len(item)!=4:raise ValueError("Invalid delivery entry")
            row=self.service._prepare(*item,now)
            identity=row[:2]
            if identity in seen:raise ValueError("Duplicate delivery identity")
            seen.add(identity);total+=len(row[3].encode())
            if total>262144:raise ValueError("Delivery batch exceeds budget")
            # Keep an independent validated snapshot across application policy callbacks.
            rows.append((row[0],row[1],row[2],decode_strict_json(row[3].encode(),max_bytes=16384,max_depth=16,max_nodes=4096)))
        # Authorize every request before resolving any preferences or sending.
        for recipient,notification_id,topic,payload in rows:
            if sync_call(self.authorize,actor,recipient,topic) is not True:raise PermissionError("Delivery denied")
        preferences={};selected=[];suppressed=[]
        for recipient,notification_id,topic,payload in rows:
            if recipient not in preferences:
                chosen=sync_call(self.preferences_for,recipient);policy=sync_call(self.policy_for,actor,recipient)
                if not isinstance(chosen,NotificationPreferences) or not isinstance(policy,NotificationPreferences):raise TypeError("Expected notification preferences")
                preferences[recipient]=(chosen,policy)
            chosen,policy=preferences[recipient]
            if not policy.allows("database",topic):reason="policy_denied"
            elif not chosen.allows("database",topic):reason=chosen.decision("database",topic)["reason"]
            else:
                selected.append((recipient,notification_id,topic,payload));continue
            suppressed.append({"recipient":recipient,"notification_id":notification_id,"reason":reason})
        return selected,suppressed,now

    def preview(self,entries,*,actor,created=None):
        selected,suppressed,_=self._plan(entries,actor,created)
        return {"selected":[{"recipient":r,"notification_id":i} for r,i,_,_ in selected],"suppressed":suppressed}

    def send(self,entries,*,actor,created=None):
        selected,suppressed,now=self._plan(entries,actor,created)
        delivered=self.service.send_many(selected,created=now) if selected else ()
        return {"delivered":[{"recipient":r,"notification_id":i} for r,i in delivered],"suppressed":suppressed}
