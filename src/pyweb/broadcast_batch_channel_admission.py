"""Authorize a complete requested channel inventory before callers subscribe."""
from itertools import islice
from .broadcast_channel_pattern_policy import ChannelPolicy

def authorize_channels(policy,user,channels,*,maximum=32):
    if not isinstance(policy,ChannelPolicy) or type(maximum) is not int or not 1<=maximum<=100:
        raise ValueError("Invalid channel admission policy")
    if isinstance(channels,str): raise ValueError("Expected channel collection")
    rows=list(islice(channels,maximum+1))
    if not rows or len(rows)>maximum or any(not isinstance(c,str) or not 1<=len(c)<=160 for c in rows) or len(set(rows))!=len(rows):
        raise ValueError("Invalid channel inventory")
    if not all(policy(user,c) for c in rows):
        raise PermissionError("Channel subscription denied")
    return tuple(rows)


def channel_inventory(channels,*,maximum=32):
    if isinstance(channels,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=100: raise ValueError('Invalid inventory')
    rows=tuple(islice(channels,maximum+1))
    if len(rows)>maximum or any(not isinstance(c,str) or not 1<=len(c)<=160 for c in rows) or len(set(rows))!=len(rows): raise ValueError('Invalid channels')
    return rows


def subscription_changes(current,requested,*,maximum=32):
    a,b=map(lambda v:channel_inventory(v,maximum=maximum),(current,requested))
    return {'join':tuple(c for c in b if c not in a),'leave':tuple(c for c in a if c not in b),'keep':tuple(c for c in b if c in a)}


def authorized_subscription_changes(policy,user,current,requested,*,maximum=32):
    rows=channel_inventory(requested,maximum=maximum)
    if rows: authorize_channels(policy,user,rows,maximum=maximum)
    return subscription_changes(current,rows,maximum=maximum)


def subscription_report(policy,user,channels,*,maximum=32):
    if not isinstance(policy,ChannelPolicy): raise ValueError('Invalid policy')
    rows=channel_inventory(channels,maximum=maximum)
    return {'allowed':tuple(c for c in rows if policy(user,c)),'denied':tuple(c for c in rows if not policy(user,c))}


def authorized_channel_union(policy,user,current,additional,*,maximum=32):
    a,b=map(lambda v:channel_inventory(v,maximum=maximum),(current,additional))
    rows=tuple(dict.fromkeys((*a,*b)))
    return authorize_channels(policy,user,rows,maximum=maximum) if rows else ()


def authorized_channel_filter(policy,user,channels,*,maximum=32):
    if not isinstance(policy,ChannelPolicy): raise ValueError('Invalid policy')
    return tuple(c for c in channel_inventory(channels,maximum=maximum) if policy(user,c))


def revoke_denied_channels(policy,user,channels,*,maximum=32):
    rows=channel_inventory(channels,maximum=maximum);allowed=authorized_channel_filter(policy,user,rows,maximum=maximum)
    return subscription_changes(rows,allowed,maximum=maximum)


def require_subscription(policy,user,channel,current,*,maximum=32):
    if channel not in channel_inventory(current,maximum=maximum): raise PermissionError('Not subscribed')
    return authorize_channels(policy,user,[channel],maximum=maximum)[0]


def subscription_capacity(channels,*,maximum=32):
    return maximum-len(channel_inventory(channels,maximum=maximum))


def subscribe_batch(policy,user,channels,subscribe,unsubscribe,*,maximum=32):
    if not callable(subscribe) or not callable(unsubscribe): raise TypeError('Expected subscription callbacks')
    rows=authorize_channels(policy,user,channels,maximum=maximum);completed=[]
    try:
        for c in rows:
            subscribe(c);completed.append(c)
    except Exception as exc:
        errors=[exc]
        for c in reversed(completed):
            try: unsubscribe(c)
            except Exception as cleanup: errors.append(cleanup)
        if len(errors)>1: raise ExceptionGroup('Subscription rollback failed',errors)
        raise
    return tuple(completed)
