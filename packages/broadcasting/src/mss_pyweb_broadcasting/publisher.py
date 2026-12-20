from pyweb.broadcast_event_schema_registry import EventSchemas
from pyweb.broadcast_channel_pattern_policy import ChannelPolicy

class Publisher:
    def __init__(self,transport,schemas,policy):
        if not callable(getattr(transport,"publish",None)) or not isinstance(schemas,EventSchemas) or not isinstance(policy,ChannelPolicy):raise TypeError("Transport, schemas and channel policy required")
        self.transport,self.schemas,self.policy=transport,schemas,policy
    def publish(self,user,channel,event,payload):
        if self.policy(user,channel) is not True:raise PermissionError("Channel publication denied")
        return self.schemas.publish(self.transport.publish,channel,event,payload)
