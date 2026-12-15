"""Outbound Slack Web API transport. No implicit retries or cross-workspace routing."""
import json
import re
import httpx

class SlackDeliveryError(RuntimeError):
    """Sanitized delivery failure; a failed response is not proof of non-delivery."""

class SlackSender:
    def __init__(self,team_id,token,authorize,*,client=None):
        if not isinstance(team_id,str) or not re.fullmatch(r"T[A-Za-z0-9]{1,63}",team_id):
            raise ValueError("Invalid workspace")
        if not isinstance(token,str) or not re.fullmatch(r"xoxb-[A-Za-z0-9-]{8,512}",token):
            raise ValueError("Bot token required")
        if not callable(authorize):raise TypeError("Explicit channel policy required")
        self.team_id,self._token,self.authorize=team_id,token,authorize
        self._owns=client is None
        self.client=client if client is not None else httpx.Client(timeout=10,follow_redirects=False)

    def __call__(self,team,channel,text,event):
        if team!=self.team_id or not isinstance(channel,str) or not re.fullmatch(r"D[A-Za-z0-9]{1,63}",channel) or not isinstance(event,str) or not re.fullmatch(r"Ev[A-Za-z0-9]{1,63}",event):
            raise ValueError("Invalid destination or event")
        if not isinstance(text,str) or not text.strip() or len(text.encode("utf-8"))>4000:
            raise ValueError("Invalid message")
        if self.authorize(team,channel,event) is not True:
            raise PermissionError("Delivery denied")
        escaped=text.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        if len(escaped)>4000:raise ValueError("Escaped message too long")
        payload={"channel":channel,"text":escaped,"mrkdwn":False,"link_names":False,"parse":"none","unfurl_links":False,"unfurl_media":False}
        try:
            with self.client.stream("POST","https://slack.com/api/chat.postMessage",json=payload,headers={"Authorization":"Bearer "+self._token,"Accept":"application/json","Accept-Encoding":"identity"},follow_redirects=False,timeout=10) as response:
                response.raise_for_status()
                if response.headers.get("content-encoding","identity").lower()!="identity":raise ValueError("Unsupported encoding")
                data=bytearray()
                for chunk in response.iter_bytes():
                    if len(data)+len(chunk)>65536:raise ValueError("Response too large")
                    data.extend(chunk)
            row=json.loads(data)
            if not isinstance(row,dict) or row.get("ok") is not True or row.get("channel")!=channel or not isinstance(row.get("ts"),str) or not re.fullmatch(r"[0-9]{1,20}\.[0-9]{1,9}",row["ts"]):
                raise ValueError("Unconfirmed delivery")
            return {"channel":channel,"message_ts":row["ts"]}
        except (httpx.HTTPError,ValueError,UnicodeError,RecursionError):
            raise SlackDeliveryError("Slack delivery could not be confirmed") from None

    def close(self):
        if self._owns:self.client.close()
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()
