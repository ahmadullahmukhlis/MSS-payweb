"""Ephemeral Redis Pub/Sub broadcasting. For durable replay, use BroadcastBus."""
from .watcher_hooks import observed, run_scheduled
import json
import math
import re
import secrets
import time
from contextlib import contextmanager

NAME = re.compile(r'[A-Za-z0-9_.:-]{1,160}\Z')
MAX_BYTES = 65536


def _name(value):
    if not isinstance(value,str) or not NAME.fullmatch(value):
        raise ValueError('Invalid broadcast name')
    return value


def _timeout(value):
    if type(value) not in (int,float) or not 0<=value<=30 or not math.isfinite(value):
        raise ValueError('Timeout must be between 0 and 30 seconds')
    return value


def _invalid_constant(value):
    raise ValueError('Invalid JSON constant')


def _unique_pairs(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('Duplicate JSON key')
        result[key]=value
    return result


def _finite_float(value):
    result=float(value)
    if not math.isfinite(result):raise ValueError('Invalid JSON number')
    return result


class RedisSubscription:
    def __init__(self,pubsub,key):
        self._pubsub=pubsub
        self._key=key
        self._closed=False

    @observed('redis','receive')
    def receive(self,timeout=1,*,max_nodes=None):
        """Return one event or None. Invalid or foreign frames are ignored."""
        if self._closed:raise RuntimeError('Redis subscription closed')
        timeout=_timeout(timeout)
        if max_nodes is not None and (type(max_nodes) is not int or max_nodes<1):raise ValueError('Invalid JSON node budget')
        message=self._pubsub.get_message(ignore_subscribe_messages=True,timeout=timeout)
        if not isinstance(message,dict) or message.get('type')!='message':
            return None
        channel=message.get('channel')
        if channel not in (self._key,self._key.encode()):
            return None
        data=message.get('data')
        if not isinstance(data,(str,bytes)):
            return None
        try:
            if len(data if isinstance(data,bytes) else data.encode('utf-8'))>MAX_BYTES:
                return None
            from .json_serialization import strict_loads
            event=strict_loads(data,max_bytes=MAX_BYTES,max_nodes=max_nodes)
            if (not isinstance(event,dict) or set(event)!={'id','payload'} or
                not isinstance(event['id'],str) or not re.fullmatch(r'[a-f0-9]{32}',event['id'])):
                return None
        except (ValueError,UnicodeError,RecursionError):
            return None
        return event

    def receive_many(self,*,limit=100,timeout=1,max_nodes=None):
        """Read up to limit events, stopping at the first absent or invalid frame."""
        if self._closed:raise RuntimeError('Redis subscription closed')
        if type(limit) is not int or not 1<=limit<=100:
            raise ValueError("Invalid receive limit")
        timeout=_timeout(timeout)
        if max_nodes is not None and (type(max_nodes) is not int or max_nodes<1):raise ValueError('Invalid JSON node budget')
        deadline=time.monotonic()+timeout
        events=[]
        for index in range(limit):
            remaining=max(0,deadline-time.monotonic())
            if index and timeout>0 and remaining==0:break
            event=self.receive(remaining) if max_nodes is None else self.receive(remaining,max_nodes=max_nodes)
            if event is None:break
            events.append(event)
        return events


class RedisBroadcast:
    """Synchronous Pub/Sub adapter. Create one subscription per consumer."""
    def __init__(self,url=None,*,namespace='pyweb',client=None):
        self.namespace=_name(namespace)
        if client is None:
            if not isinstance(url,str) or not url.startswith(('redis://','rediss://')):
                raise ValueError('Redis or TLS Redis URL required')
            import redis
            client=redis.Redis.from_url(url,decode_responses=True,
                socket_connect_timeout=5,socket_timeout=35)
            self._owned=True
        else:
            if url is not None:
                raise ValueError('Specify a URL or a client, not both')
            self._owned=False
        self.client=client
        self._closed=False

    def key(self,channel):
        # Length-prefixed namespace avoids collisions when names contain colons.
        return f'pyweb:broadcast:{len(self.namespace)}:{self.namespace}:{_name(channel)}'

    @observed('redis','publish')
    def publish(self,channel,payload,*,max_nodes=None):
        if self._closed:raise RuntimeError('Redis broadcast closed')
        if max_nodes is not None and (type(max_nodes) is not int or max_nodes<1):raise ValueError('Invalid JSON node budget')
        key=self.key(channel)
        event={'id':secrets.token_hex(16),'payload':payload}
        raw=json.dumps(event,ensure_ascii=False,allow_nan=False,separators=(',',':'))
        if len(raw.encode('utf-8'))>MAX_BYTES:
            raise ValueError('Broadcast payload too large')
        from .json_serialization import strict_loads
        strict_loads(raw,max_bytes=MAX_BYTES,max_nodes=max_nodes)
        subscribers=self.client.publish(key,raw)
        if type(subscribers) is not int or subscribers<0:raise RuntimeError('Invalid Redis subscriber count')
        return {'id':event['id'],'subscribers':subscribers}

    def publish_many(self,messages,*,max_bytes=1048576,max_nodes=None):
        """Publish a prevalidated channel mapping; delivery is not group-atomic."""
        from collections.abc import Mapping
        from .json_serialization import strict_loads
        if self._closed:raise RuntimeError('Redis broadcast closed')
        if not isinstance(messages,Mapping) or not 1<=len(messages)<=100:
            raise ValueError("Invalid broadcast selection")
        if type(max_bytes) is not int or not 1<=max_bytes<=100*MAX_BYTES:
            raise ValueError("Invalid broadcast byte budget")
        if max_nodes is not None and (type(max_nodes) is not int or max_nodes<1):raise ValueError('Invalid JSON node budget')
        prepared=[]
        total=0
        for channel,payload in messages.items():
            key=self.key(channel)
            event={'id':secrets.token_hex(16),'payload':payload}
            raw=json.dumps(event,ensure_ascii=False,allow_nan=False,separators=(',',':'))
            size=len(raw.encode('utf-8'))
            total+=size
            if size>MAX_BYTES or total>max_bytes:raise ValueError("Broadcast payload budget exceeded")
            strict_loads(raw,max_bytes=MAX_BYTES,max_nodes=max_nodes)
            prepared.append((channel,key,event['id'],raw))
        if len({channel for channel,_,_,_ in prepared})!=len(prepared):raise ValueError("Duplicate channel")
        result={}
        for channel,key,identity,raw in prepared:
            subscribers=self.client.publish(key,raw)
            if type(subscribers) is not int or subscribers<0:raise RuntimeError('Invalid Redis subscriber count')
            result[channel]={'id':identity,'subscribers':subscribers}
        return result

    @contextmanager
    def subscribe(self,channel,*,ready_timeout=5):
        if self._closed:raise RuntimeError('Redis broadcast closed')
        key=self.key(channel)
        ready_timeout=_timeout(ready_timeout)
        pubsub=self.client.pubsub(ignore_subscribe_messages=False)
        subscription=None
        try:
            pubsub.subscribe(key)
            deadline=time.monotonic()+ready_timeout
            while True:
                remaining=max(0,deadline-time.monotonic())
                message=pubsub.get_message(ignore_subscribe_messages=False,timeout=remaining)
                if isinstance(message,dict) and message.get('type')=='subscribe' and message.get('channel') in (key,key.encode()):
                    break
                if time.monotonic()>=deadline:
                    raise TimeoutError('Redis subscription acknowledgement timed out')
            subscription=RedisSubscription(pubsub,key)
            yield subscription
        finally:
            if subscription is not None:subscription._closed=True
            pubsub.close()

    def close(self):
        if not self._closed:
            if self._owned:self.client.close()
            self._closed=True

    def __enter__(self):
        if self._closed:raise RuntimeError('Redis broadcast closed')
        return self

    def __exit__(self,*args):
        self.close()
