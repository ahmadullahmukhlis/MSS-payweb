import re

class ChannelContract:
    def __init__(self,namespace):
        if not isinstance(namespace,str) or not re.fullmatch("[a-z][a-z0-9_-]{0,31}",namespace):raise ValueError("Invalid namespace")
        self.namespace=namespace
    def channel(self,identity,*,private=True):
        if not isinstance(identity,str) or not re.fullmatch("[A-Za-z0-9_-]{1,128}",identity):raise ValueError("Invalid identity")
        return ("private-" if private else "")+self.namespace+"."+identity
    def authorize(self,actor,identity,policy):
        self.channel(identity)
        return policy(actor,identity) is True

def validate_identity(contract,identity):
    contract.channel(identity)
    return identity

def parse_channel(contract,channel):
    if not isinstance(channel,str):raise ValueError("Invalid channel")
    for private in (True,False):
        prefix=("private-" if private else "")+contract.namespace+"."
        if channel.startswith(prefix):
            identity=channel[len(prefix):]
            if contract.channel(identity,private=private)==channel:return {"identity":identity,"private":private}
    raise ValueError("Unexpected namespace")

def private_channel(contract,identity):
    return contract.channel(validate_identity(contract,identity),private=True)

def public_channel(contract,identity):
    return contract.channel(validate_identity(contract,identity),private=False)

def require_private_channel(contract,channel):
    row=parse_channel(contract,channel)
    if not row["private"]:raise PermissionError("Private channel required")
    return row["identity"]

def authorize_private(contract,actor,channel,policy):
    identity=require_private_channel(contract,channel)
    return actor is not None and callable(policy) and contract.authorize(actor,identity,policy)

def require_authorized(contract,actor,channel,policy):
    if not authorize_private(contract,actor,channel,policy):raise PermissionError("Channel denied")
    return channel

def channel_batch(contract,identities,*,private=True):
    if type(private) is not bool or not isinstance(identities,(tuple,list)) or not 1<=len(identities)<=100:raise ValueError("Invalid channel batch")
    rows=tuple(contract.channel(i,private=private) for i in identities)
    if len(set(rows))!=len(rows):raise ValueError("Duplicate channels")
    return rows

def publish_private(contract,publish,actor,identity,payload,*,policy):
    channel=require_authorized(contract,actor,private_channel(contract,identity),policy)
    return publish(channel,payload)

def channel_report(contract,channels):
    if not isinstance(channels,(tuple,list)) or len(channels)>100:raise ValueError("Invalid channel selection")
    rows=tuple(parse_channel(contract,c) for c in channels)
    return {"count":len(rows),"private":sum(r["private"] for r in rows),"public":sum(not r["private"] for r in rows)}
