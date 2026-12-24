"""Telegram Bot API transport for explicitly authorized private-chat destinations."""
from .http_json_body_strict import decode_strict_json
from .http_response_stream_budget import bounded_chunks
from .orm_tools import sync_call
import re
import httpx

class TelegramDeliveryError(RuntimeError):
    """Sanitized delivery failure; delivery may already have occurred."""

class TelegramSender:
    def __init__(self,token,authorize,*,client=None):
        if not isinstance(token,str) or not re.fullmatch(r"[0-9]{1,20}:[A-Za-z0-9_-]{20,128}",token):
            raise ValueError("Invalid bot credential")
        if not callable(authorize):raise TypeError("Explicit chat policy required")
        self._token,self.authorize=token,authorize
        self._owns=client is None
        self._closed=False
        self.client=client if client is not None else httpx.Client(timeout=10,follow_redirects=False)

    def __call__(self,chat,text):
        if self._closed:raise RuntimeError('Sender closed')
        if type(chat) is not int or not 1<=chat<2**63:raise ValueError("Invalid private chat")
        if not isinstance(text,str) or not text.strip() or len(text.encode("utf-8"))>4096:
            raise ValueError("Invalid message")
        if sync_call(self.authorize,chat) is not True:raise PermissionError("Delivery denied")
        try:
            with self.client.stream("POST","https://api.telegram.org/bot"+self._token+"/sendMessage",
                    json={"chat_id":chat,"text":text,"link_preview_options":{"is_disabled":True}},
                    headers={"Accept":"application/json","Accept-Encoding":"identity"},follow_redirects=False,timeout=10) as response:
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
            if not isinstance(row,dict) or row.get("ok") is not True or not isinstance(row.get("result"),dict):
                raise ValueError("Unconfirmed delivery")
            result=row["result"];target=result.get("chat")
            if not isinstance(target,dict) or type(target.get("id")) is not int or target["id"]!=chat or target.get("type")!="private" or type(result.get("message_id")) is not int or result["message_id"]<=0:
                raise ValueError("Invalid delivery receipt")
            return {"chat_id":chat,"message_id":result["message_id"]}
        except (httpx.HTTPError,ValueError,TypeError,UnicodeError,RecursionError):
            raise TelegramDeliveryError("Telegram delivery could not be confirmed") from None

    def close(self):
        if not self._closed:
            self._closed=True
            if self._owns:self.client.close()
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()
