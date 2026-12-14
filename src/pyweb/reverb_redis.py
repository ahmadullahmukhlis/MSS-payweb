"""Read-only, ephemeral browser delivery of the existing Redis broadcast format."""
import asyncio, json, re, time
from threading import Lock
from urllib.parse import urlsplit
from fastapi import APIRouter,WebSocket,WebSocketDisconnect
from starlette.concurrency import run_in_threadpool
from .auth import User
from .security import BrowserSession,digest
from .redis_broadcast import NAME,MAX_BYTES,_name,_invalid_constant

def decode_event(message,key):
    if not message or message.get("type")!="message" or message.get("channel") not in (key,key.encode()):
        return None
    data=message.get("data")
    if not isinstance(data,(str,bytes)): return None
    try:
        if len(data if isinstance(data,bytes) else data.encode())>MAX_BYTES: return None
        event=json.loads(data,parse_constant=_invalid_constant)
    except (ValueError,UnicodeError,RecursionError): return None
    if not isinstance(event,dict) or set(event)!={"id","payload"} or not isinstance(event["id"],str) or not re.fullmatch(r"[a-f0-9]{32}",event["id"]):
        return None
    return event

def redis_websocket_router(client,auth,authorize,*,origins,namespace="pyweb",max_connections=100,max_lifetime=900):
    namespace=_name(namespace)
    if isinstance(origins,str): raise ValueError("Explicit origin collection required")
    allowed=frozenset(origins)
    if not allowed or not all(isinstance(o,str) and urlsplit(o).scheme in ("https","http") and urlsplit(o).hostname
        and not any((urlsplit(o).path,urlsplit(o).query,urlsplit(o).fragment,urlsplit(o).username,urlsplit(o).password)) for o in allowed):
        raise ValueError("Explicit browser origins required")
    if type(max_connections) is not int or not 1<=max_connections<=10000 or type(max_lifetime) is not int or not 1<=max_lifetime<=3600:
        raise ValueError("Invalid socket limits")
    lock,active=Lock(),0
    router=APIRouter(prefix="/broadcast")
    def permitted(raw,channel):
        with auth.db.transaction() as s:
            session=s.get(BrowserSession,digest(raw))
            if not session or session.expires<=time.time(): return False
            user=s.get(User,session.user_id)
            return user is not None and authorize({"id":user.id,"email":user.email},channel) is True

    @router.websocket("/redis/{channel}")
    async def stream(socket:WebSocket,channel:str):
        nonlocal active
        raw=socket.cookies.get(auth.sessions.cookie,"")
        if len(socket.headers.getlist("origin"))!=1 or socket.headers.get("origin") not in allowed or not raw or len(raw)>256 or not NAME.fullmatch(channel):
            await socket.close(code=1008); return
        if not await run_in_threadpool(permitted,raw,channel):
            await socket.close(code=1008); return
        with lock:
            reserved=active<max_connections
            if reserved: active+=1
        if not reserved:
            await socket.close(code=1013); return
        reader=None
        key=f"pyweb:broadcast:{len(namespace)}:{namespace}:{channel}"
        try:
            async with client.pubsub(ignore_subscribe_messages=False) as pubsub:
                await asyncio.wait_for(pubsub.subscribe(key),timeout=5)
                deadline=time.monotonic()+5
                while True:
                    remaining=deadline-time.monotonic()
                    if remaining<=0: raise TimeoutError("Subscription unavailable")
                    ack=await asyncio.wait_for(pubsub.get_message(timeout=remaining),timeout=remaining)
                    if ack and ack.get("type")=="subscribe" and ack.get("channel") in (key,key.encode()): break
                await socket.accept()
                reader=asyncio.create_task(socket.receive())
                deadline=time.monotonic()+max_lifetime
                while time.monotonic()<deadline:
                    if reader.done():
                        if reader.result()["type"]!="websocket.disconnect": await socket.close(code=1008)
                        return
                    if not await run_in_threadpool(permitted,raw,channel):
                        await socket.close(code=1008); return
                    message=await asyncio.wait_for(pubsub.get_message(ignore_subscribe_messages=True,timeout=1),timeout=3)
                    event=decode_event(message,key)
                    if event:
                        if not await run_in_threadpool(permitted,raw,channel):
                            await socket.close(code=1008); return
                        await asyncio.wait_for(socket.send_json(event),timeout=10)
                    await asyncio.sleep(.01)
                await socket.close(code=1000)
        except WebSocketDisconnect: pass
        except (TimeoutError,ConnectionError):
            try: await socket.close(code=1013)
            except RuntimeError: pass
        finally:
            if reader is not None:
                reader.cancel()
                await asyncio.gather(reader,return_exceptions=True)
            with lock: active-=1
    return router
