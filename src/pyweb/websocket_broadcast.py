"""Authenticated, read-only WebSocket delivery over the existing SQL broadcast bus."""
import asyncio
import math
import re
import time
from threading import Lock
from urllib.parse import urlsplit

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool
from .auth import User
from .security import BrowserSession, digest

CHANNEL = re.compile(r'[A-Za-z0-9_.:-]{1,160}\Z')


def websocket_router(bus, auth, authorize, *, origins, interval=1.0, max_connections=100,
                     max_lifetime=900):
    """Authorize a browser session and channel before accepting and before every batch."""
    if isinstance(origins,str):
        raise ValueError('Origins must be a collection')
    allowed=frozenset(origins)
    if not allowed or not all(isinstance(o,str) and
        urlsplit(o).scheme in ('http','https') and urlsplit(o).hostname and
        not any((urlsplit(o).path,urlsplit(o).query,urlsplit(o).fragment,
                 urlsplit(o).username,urlsplit(o).password)) for o in allowed):
        raise ValueError('Explicit browser origins required')
    if not math.isfinite(interval) or not .05<=interval<=30:
        raise ValueError('Invalid polling interval')
    if type(max_connections) is not int or not 1<=max_connections<=10000:
        raise ValueError('Invalid connection limit')
    if not 1<=max_lifetime<=3600:
        raise ValueError('Invalid connection lifetime')
    lock=Lock()
    active=0
    router=APIRouter(prefix='/broadcast',tags=['broadcast sockets'])

    def permitted(raw,channel):
        with auth.db.transaction() as s:
            session=s.get(BrowserSession,digest(raw))
            if not session or session.expires<=time.time():
                return False
            user=s.get(User,session.user_id)
            return bool(user and authorize({'id':user.id,'email':user.email},channel))

    @router.websocket('/ws/{channel}')
    async def stream(socket:WebSocket,channel:str):
        nonlocal active
        raw=socket.cookies.get(auth.sessions.cookie,'')
        values=socket.query_params.getlist('after')
        cursor=values[0] if len(values)==1 else '0' if not values else ''
        if (socket.headers.get('origin') not in allowed or not raw or len(raw)>256
            or not CHANNEL.fullmatch(channel) or not re.fullmatch(r'[0-9]{1,19}',cursor)
            or int(cursor)>2**63-1):
            await socket.close(code=1008)
            return
        after=int(cursor)
        if not await run_in_threadpool(permitted,raw,channel):
            await socket.close(code=1008)
            return
        with lock:
            reserved=active<max_connections
            if reserved: active+=1
        if not reserved:
            await socket.close(code=1013)
            return
        reader=None
        try:
            await socket.accept()
            # No client publish, subscriptions or arbitrary commands on this socket.
            reader=asyncio.create_task(socket.receive())
            deadline=time.monotonic()+max_lifetime
            while time.monotonic()<deadline:
                if reader.done():
                    message=reader.result()
                    if message['type']!='websocket.disconnect':
                        await socket.close(code=1008)
                    return
                if not await run_in_threadpool(permitted,raw,channel):
                    await socket.close(code=1008)
                    return
                events=await run_in_threadpool(bus.poll,channel,after,100)
                # Recheck after polling; a policy change may have happened during I/O.
                if events:
                    if not await run_in_threadpool(permitted,raw,channel):
                        await socket.close(code=1008)
                        return
                    await asyncio.wait_for(socket.send_json({'events':events}),timeout=10)
                    after=events[-1]['id']
                await asyncio.wait({reader},timeout=interval)
            await socket.close(code=1000)
        except (WebSocketDisconnect, asyncio.TimeoutError):
            return
        finally:
            if reader is not None:
                reader.cancel()
                await asyncio.gather(reader,return_exceptions=True)
            with lock: active-=1
    return router
