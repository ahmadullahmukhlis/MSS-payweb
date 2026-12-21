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

    def message_count(self,messages):
        return len(self.prepare_messages(messages))

    def content_sizes(self,messages):
        return tuple(self.message_bytes(v) for v in self.prepare_messages(messages))

    def remaining_capacity(self,messages):
        r=self.usage_report(messages)
        return r['remaining_messages'],r['remaining_bytes']

    def require_system_first(self,messages):
        rows=self.prepare_messages(messages)
        if any(v['role']=='system' for v in rows[1:]): raise ValueError('System message must be first')
        return rows

    def require_pending_user(self,messages):
        rows=self.require_system_first(messages)
        if rows[-1]['role']!='user' or not rows[-1]['content'].strip(): raise ValueError('Pending user message required')
        return rows

    def require_turn_order(self,messages):
        rows=self.require_system_first(messages);body=rows[1:] if rows[0]['role']=='system' else rows
        if not body or any(v['role']!=('user' if i%2==0 else 'assistant') for i,v in enumerate(body)): raise ValueError('Invalid turn order')
        return rows

    def message_role_indices(self,messages,role):
        if role not in ('system','user','assistant'): raise ValueError('Invalid role')
        return tuple(i for i,v in enumerate(self.prepare_messages(messages)) if v['role']==role)

    def message_role_bytes(self,messages):
        result={}
        for v in self.prepare_messages(messages): result[v['role']]=result.get(v['role'],0)+self.message_bytes(v)
        return result

    def require_nonblank_messages(self,messages):
        rows=self.prepare_messages(messages)
        if any(not v['content'].strip() for v in rows): raise ValueError('Blank message')
        return rows

    def complete_strict_turns(self,messages):
        rows=self.require_turn_order(messages);rows=self.require_nonblank_messages(rows);rows=self.require_pending_user(rows)
        return self.provider.complete(rows)
