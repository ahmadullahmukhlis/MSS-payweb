"""Outbound Slack Web API transport. No implicit retries or cross-workspace routing."""
from .http_json_body_strict import decode_strict_json
from .http_response_stream_budget import bounded_chunks
from .orm_tools import sync_call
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
        self._closed=False
        self.client=client if client is not None else httpx.Client(timeout=10,follow_redirects=False)

    def __call__(self,team,channel,text,event):
        if self._closed:raise RuntimeError('Sender closed')
        if team!=self.team_id or not isinstance(channel,str) or not re.fullmatch(r"D[A-Za-z0-9]{1,63}",channel) or not isinstance(event,str) or not re.fullmatch(r"Ev[A-Za-z0-9]{1,63}",event):
            raise ValueError("Invalid destination or event")
        if not isinstance(text,str) or not text.strip() or len(text.encode("utf-8"))>4000:
            raise ValueError("Invalid message")
        if sync_call(self.authorize,team,channel,event) is not True:
            raise PermissionError("Delivery denied")
        escaped=text.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        if len(escaped)>4000:raise ValueError("Escaped message too long")
        payload={"channel":channel,"text":escaped,"mrkdwn":False,"link_names":False,"parse":"none","unfurl_links":False,"unfurl_media":False}
        try:
            with self.client.stream("POST","https://slack.com/api/chat.postMessage",json=payload,headers={"Authorization":"Bearer "+self._token,"Accept":"application/json","Accept-Encoding":"identity"},follow_redirects=False,timeout=10) as response:
                response.raise_for_status()
                codings=response.headers.get_list("content-encoding")
                if codings and [v.strip().lower() for v in codings]!=["identity"]:
                    raise ValueError("Unsupported encoding")
                lengths=response.headers.get_list("content-length")
                if len(lengths)>1 or lengths and (not lengths[0].isascii() or not lengths[0].isdecimal()
                        or len(lengths[0])>10 or int(lengths[0])>65536):
                    raise ValueError("Invalid response length")
                if lengths and "transfer-encoding" in response.headers:
                    raise ValueError("Ambiguous response framing")
                chunks=iter((response.content,)) if response.is_stream_consumed else response.iter_raw()
                raw=b"".join(bounded_chunks(chunks,max_bytes=65536,max_chunks=4096))
                if lengths and len(raw)!=int(lengths[0]):raise ValueError("Response length mismatch")
            row=decode_strict_json(raw,max_bytes=65536,max_depth=32,max_nodes=10000)
            if not isinstance(row,dict) or row.get("ok") is not True or row.get("channel")!=channel or not isinstance(row.get("ts"),str) or not re.fullmatch(r"[0-9]{1,20}\.[0-9]{1,9}",row["ts"]):
                raise ValueError("Unconfirmed delivery")
            return {"channel":channel,"message_ts":row["ts"]}
        except (httpx.HTTPError,ValueError,TypeError,UnicodeError,RecursionError):
            raise SlackDeliveryError("Slack delivery could not be confirmed") from None

    def close(self):
        if not self._closed:
            self._closed=True
            if self._owns:self.client.close()
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()
