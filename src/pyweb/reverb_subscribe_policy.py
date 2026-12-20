"""Application-owned authorization for ephemeral Redis subscriptions."""
from contextlib import contextmanager
from .redis_broadcast import RedisBroadcast,NAME,_timeout
class AuthorizedSubscription:
    def __init__(self,subscription,principal,channel,authorize):
        self._subscription,self._principal,self._channel,self._authorize=subscription,principal,channel,authorize
        self._active=True
    def _permit(self):
        if not self._active: raise RuntimeError("Subscription closed")
        if self._principal is None or self._authorize(self._principal,self._channel) is not True: raise PermissionError("Subscription denied")
    def receive(self,timeout=1):
        self._permit()
        event=self._subscription.receive(_timeout(timeout))
        self._permit()
        return event
@contextmanager
def subscribe_channel(transport,principal,channel,authorize,*,ready_timeout=5):
    if not isinstance(transport,RedisBroadcast) or not callable(authorize): raise TypeError("Broadcast transport and policy required")
    if not isinstance(channel,str) or not NAME.fullmatch(channel): raise ValueError("Invalid channel")
    _timeout(ready_timeout)
    if principal is None or authorize(principal,channel) is not True: raise PermissionError("Subscription denied")
    with transport.subscribe(channel,ready_timeout=ready_timeout) as subscription:
        checked=AuthorizedSubscription(subscription,principal,channel,authorize)
        try:
            checked._permit()
            yield checked
        finally: checked._active=False
