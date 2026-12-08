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
