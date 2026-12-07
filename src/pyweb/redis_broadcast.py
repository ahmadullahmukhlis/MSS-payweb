"""Optional native Redis Pub/Sub transport for ephemeral application events."""
from contextlib import contextmanager
import json
import math
import re
import time

NAME = re.compile(r'[A-Za-z0-9_.:-]{1,160}\Z')
NAMESPACE = re.compile(r'[A-Za-z0-9_-]{1,80}\Z')
MAX_BYTES = 65536


class Subscription:
    def __init__(self, stream, key):
        self._stream = stream
        self._key = key

    def receive(self, timeout=1.0):
        if type(timeout) not in (float, int) or not math.isfinite(timeout) or not 0 <= timeout <= 30:
            raise ValueError('Invalid receive timeout')
        deadline = time.monotonic() + timeout
        while True:
            message = self._stream.get_message(timeout=max(0, deadline-time.monotonic()))
            if message is None:
                return None
            if message['type'] == 'message' and message['channel'] == self._key:
                data = message['data']
                if not isinstance(data, str) or len(data.encode('utf-8')) > MAX_BYTES:
                    raise ValueError('Invalid broadcast payload')
                def invalid(value):
                    raise ValueError('Non-finite broadcast value')
                return {'payload': json.loads(data, parse_constant=invalid)}
            if time.monotonic() >= deadline:
                return None


class RedisBroadcast:
    """Live delivery only; disconnected subscribers miss messages."""
    def __init__(self, url=None, *, namespace='default', client=None):
        if not isinstance(namespace, str) or not NAMESPACE.fullmatch(namespace):
            raise ValueError('Invalid broadcast namespace')
        if (url is None) == (client is None):
            raise ValueError('Provide exactly one Redis URL or injected client')
        self._owned = client is None
        if client is None:
            from redis import Redis
            client = Redis.from_url(url, decode_responses=True, socket_connect_timeout=5, socket_timeout=35)
        self.client = client
        self.namespace = namespace

    def key(self, channel):
        if not isinstance(channel, str) or not NAME.fullmatch(channel):
            raise ValueError('Invalid broadcast channel')
        return 'pyweb:broadcast:'+self.namespace+':'+channel

    def publish(self, channel, payload):
        key = self.key(channel)
        body = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
        if len(body.encode('utf-8')) > MAX_BYTES:
            raise ValueError('Broadcast payload too large')
        return self.client.publish(key, body)

    @contextmanager
    def subscribe(self, channel, *, ready_timeout=5.0):
        key = self.key(channel)
        if type(ready_timeout) not in (int, float) or not math.isfinite(ready_timeout) or not 0 < ready_timeout <= 30:
            raise ValueError('Invalid subscription timeout')
        stream = self.client.pubsub(ignore_subscribe_messages=False)
        try:
            stream.subscribe(key)
            deadline = time.monotonic() + ready_timeout
            while time.monotonic() < deadline:
                event = stream.get_message(timeout=max(0, deadline-time.monotonic()))
                if event and event['type'] == 'subscribe' and event['channel'] == key:
                    break
            else:
                raise TimeoutError('Redis subscription not acknowledged')
            yield Subscription(stream, key)
        finally:
            stream.close()

    def close(self):
        if self._owned:
            self.client.close()
