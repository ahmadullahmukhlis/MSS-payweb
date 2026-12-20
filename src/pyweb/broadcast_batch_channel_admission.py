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
