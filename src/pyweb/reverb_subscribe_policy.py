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

def subscription_channels(channels):
    if not isinstance(channels,(tuple,list)) or not 1<=len(channels)<=32 or any(not isinstance(c,str) or not NAME.fullmatch(c) for c in channels) or len(set(channels))!=len(channels):raise ValueError('Invalid channel selection')
    return tuple(channels)

def require_subscription_channels(principal,channels,authorize):
    channels=subscription_channels(channels)
    if principal is None or not callable(authorize) or any(authorize(principal,c) is not True for c in channels):raise PermissionError('Subscription denied')
    return channels

def subscription_budget(*,maximum=100,timeout=1,total_timeout=30):
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError('Invalid event budget')
    return dict(maximum=maximum,timeout=_timeout(timeout),total_timeout=_timeout(total_timeout))

def receive_batch(subscription,*,maximum=100,timeout=1,total_timeout=30):
    import time
    if not isinstance(subscription,AuthorizedSubscription):raise TypeError('Authorized subscription required')
    subscription_budget(maximum=maximum,timeout=timeout,total_timeout=total_timeout);subscription._permit();deadline=time.monotonic()+total_timeout;events=[]
    for _ in range(maximum):
        remaining=deadline-time.monotonic()
        if remaining<=0:break
        event=subscription.receive(min(timeout,remaining))
        if event is None:break
        events.append(event)
    subscription._permit()
    return tuple(events)

def receive_payloads(subscription,**options):
    return tuple(event['payload'] for event in receive_batch(subscription,**options))

def receive_matching(subscription,predicate,**options):
    if not callable(predicate):raise TypeError('Predicate required')
    from .orm_tools import sync_call
    rows=receive_batch(subscription,**options);subscription._permit();return tuple(row for row in rows if sync_call(predicate,row) is True)

def receive_each(subscription,callback,**options):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError('Callback required')
    count=0
    for event in receive_batch(subscription,**options):
        subscription._permit();sync_call(callback,event);count+=1
    return count

def subscribe_channels(transport,principal,channels,authorize,*,ready_timeout=5):
    from contextlib import ExitStack,contextmanager
    channels=require_subscription_channels(principal,channels,authorize);_timeout(ready_timeout)
    @contextmanager
    def opened():
        with ExitStack() as stack:
            yield {channel:stack.enter_context(subscribe_channel(transport,principal,channel,authorize,ready_timeout=ready_timeout)) for channel in channels}
    return opened()

def receive_channel_batches(subscriptions,**options):
    if not isinstance(subscriptions,dict):raise TypeError('Subscription mapping required')
    subscription_channels(list(subscriptions));subscription_budget(**options)
    if any(not isinstance(s,AuthorizedSubscription) or s._channel!=channel for channel,s in subscriptions.items()):raise ValueError('Invalid subscription mapping')
    for s in subscriptions.values():s._permit()
    return {channel:receive_batch(s,**options) for channel,s in subscriptions.items()}

def receive_channel_payloads(subscriptions,**options):
    return {channel:tuple(event['payload'] for event in events) for channel,events in receive_channel_batches(subscriptions,**options).items()}
