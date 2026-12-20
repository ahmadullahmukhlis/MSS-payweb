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

    def message_bytes(self,message):
        if not isinstance(message,dict) or set(message)!={"role","content"} or message["role"] not in ("system","user","assistant") or not isinstance(message["content"],str):raise ValueError("Invalid chat message")
        return len(message["content"].encode("utf-8"))

    def prepare_messages(self,messages):
        if not isinstance(messages,list) or not 1<=len(messages)<=self.max_messages:raise ValueError("Invalid messages")
        if sum(self.message_bytes(msg) for msg in messages)>self.max_bytes:raise ValueError("Chat input exceeds budget")
        return [dict(msg) for msg in messages]

    def usage_report(self,messages):
        prepared=self.prepare_messages(messages)
        size=sum(self.message_bytes(msg) for msg in prepared)
        return {"messages":len(prepared),"bytes":size,"remaining_bytes":self.max_bytes-size,"remaining_messages":self.max_messages-len(prepared)}

    def role_counts(self,messages):
        from collections import Counter
        return dict(Counter(msg["role"] for msg in self.prepare_messages(messages)))

    def append_message(self,messages,role,content):
        if not isinstance(messages,list):raise ValueError("Expected message list")
        return self.prepare_messages([*messages,{"role":role,"content":content}])

    def with_system_prompt(self,messages,prompt):
        prepared=self.prepare_messages(messages)
        if any(msg["role"]=="system" for msg in prepared):raise ValueError("Existing system prompt")
        return self.prepare_messages([{"role":"system","content":prompt},*prepared])

    def require_user_message(self,messages):
        prepared=self.prepare_messages(messages)
        if not any(msg["role"]=="user" and msg["content"].strip() for msg in prepared):raise ValueError("User message required")
        return prepared

    def last_user_message(self,messages):
        return next((msg["content"] for msg in reversed(self.prepare_messages(messages)) if msg["role"]=="user"),None)

    def with_budget(self,*,max_messages,max_bytes):
        return ChatContract(self.provider,max_messages=max_messages,max_bytes=max_bytes)

    def complete_user_chat(self,messages):
        return self.provider.complete(self.require_user_message(messages))
