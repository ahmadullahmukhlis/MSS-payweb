"""Telegram Bot API transport for explicitly authorized private-chat destinations."""
import json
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
        self.client=client if client is not None else httpx.Client(timeout=10,follow_redirects=False)

    def __call__(self,chat,text):
        if type(chat) is not int or not 1<=chat<2**63:raise ValueError("Invalid private chat")
        if not isinstance(text,str) or not text.strip() or len(text.encode("utf-8"))>4096:
            raise ValueError("Invalid message")
        if self.authorize(chat) is not True:raise PermissionError("Delivery denied")
        try:
            with self.client.stream("POST","https://api.telegram.org/bot"+self._token+"/sendMessage",
                    json={"chat_id":chat,"text":text,"link_preview_options":{"is_disabled":True}},
                    headers={"Accept":"application/json","Accept-Encoding":"identity"},follow_redirects=False,timeout=10) as response:
                response.raise_for_status()
                if response.headers.get("content-encoding","identity").lower()!="identity":raise ValueError("Unsupported encoding")
                data=bytearray()
                for chunk in response.iter_bytes():
                    if len(data)+len(chunk)>65536:raise ValueError("Response too large")
                    data.extend(chunk)
            row=json.loads(data)
            if not isinstance(row,dict) or row.get("ok") is not True or not isinstance(row.get("result"),dict):
                raise ValueError("Unconfirmed delivery")
            result=row["result"];target=result.get("chat")
            if not isinstance(target,dict) or type(target.get("id")) is not int or target["id"]!=chat or target.get("type")!="private" or type(result.get("message_id")) is not int or result["message_id"]<=0:
                raise ValueError("Invalid delivery receipt")
            return {"chat_id":chat,"message_id":result["message_id"]}
        except (httpx.HTTPError,ValueError,UnicodeError,RecursionError):
            raise TelegramDeliveryError("Telegram delivery could not be confirmed") from None

    def close(self):
        if self._owns:self.client.close()
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()
