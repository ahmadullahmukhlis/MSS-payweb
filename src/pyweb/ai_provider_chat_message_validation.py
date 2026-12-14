from .ai import OpenAICompatible
class ChatContract:
    def __init__(self,provider,*,max_messages=64,max_bytes=65536):
        if type(max_messages) is not int or not 1<=max_messages<=256 or type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid chat budget")
        self.provider,self.max_messages,self.max_bytes=provider,max_messages,max_bytes
    def complete(self,messages):
        if not isinstance(messages,list) or not 1<=len(messages)<=self.max_messages:raise ValueError("Invalid messages")
        total=0
        validated=[]
        for message in messages:
            if not isinstance(message,dict) or set(message)!={"role","content"} or message["role"] not in ("system","user","assistant") or not isinstance(message["content"],str):raise ValueError("Invalid chat message")
            total+=len(message["content"].encode())
            if total>self.max_bytes:raise ValueError("Chat input exceeds budget")
            validated.append(dict(message))
        return self.provider.complete(validated)
    def embed(self,text):return self.provider.embed(text)
