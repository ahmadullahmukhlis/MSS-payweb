"""Metadata-preserving completion response adapter."""
from dataclasses import dataclass
from .ai import OpenAICompatible
@dataclass(frozen=True)
class CompletionResult:
    text:str
    model:str
    input_tokens:int
    output_tokens:int
    total_tokens:int

    def validate(self):
        if not isinstance(self.text,str) or len(self.text.encode())>262144 or not isinstance(self.model,str) or not 1<=len(self.model)<=128: raise ValueError('Invalid completion')
        if any(type(v) is not int or not 0<=v<=10**9 for v in (self.input_tokens,self.output_tokens,self.total_tokens)) or self.input_tokens+self.output_tokens!=self.total_tokens: raise ValueError('Invalid token usage')
        return self

    def as_dict(self):
        self.validate()
        return {'text':self.text,'model':self.model,'input_tokens':self.input_tokens,'output_tokens':self.output_tokens,'total_tokens':self.total_tokens}

    def usage(self):
        self.validate()
        return {'input_tokens':self.input_tokens,'output_tokens':self.output_tokens,'total_tokens':self.total_tokens}

    def output_ratio(self):
        self.validate()
        return self.output_tokens/self.total_tokens if self.total_tokens else None

    def within_budget(self,*,input_limit,output_limit,total_limit):
        self.validate()
        if any(type(v) is not int or v<0 for v in (input_limit,output_limit,total_limit)): raise ValueError('Invalid token budget')
        return self.input_tokens<=input_limit and self.output_tokens<=output_limit and self.total_tokens<=total_limit

    def require_budget(self,**limits):
        if not self.within_budget(**limits): raise ValueError('Token budget exceeded')
        return self

    def text_bytes(self):
        return len(self.text.encode('utf-8'))

    def estimated_cost(self,input_per_million,output_per_million):
        from decimal import Decimal
        self.validate()
        if any(not isinstance(v,(str,Decimal)) for v in (input_per_million,output_per_million)): raise TypeError('Decimal prices required')
        a,b=map(Decimal,(input_per_million,output_per_million))
        if any(not v.is_finite() or v<0 for v in (a,b)): raise ValueError('Invalid price')
        return (a*self.input_tokens+b*self.output_tokens)/Decimal(1000000)

    @classmethod
    def from_dict(cls,row):
        if not isinstance(row,dict) or set(row)!={'text','model','input_tokens','output_tokens','total_tokens'}: raise ValueError('Invalid completion record')
        return cls(**row).validate()

    def redacted(self):
        return {'model':self.model,**self.usage(),'text_bytes':self.text_bytes()}

def complete_with_usage(provider,messages,*,max_tokens=1024):
    if not isinstance(provider,OpenAICompatible):raise TypeError("Compatible provider required")
    if type(max_tokens) is not int or not 1<=max_tokens<=8192:raise ValueError("Invalid output budget")
    if not isinstance(messages,list) or not 1<=len(messages)<=64 or any(not isinstance(m,dict) or set(m)!={"role","content"} or m["role"] not in ("system","user","assistant") or not isinstance(m["content"],str) for m in messages) or sum(len(m["content"].encode()) for m in messages)>65536:raise ValueError("Invalid messages")
    row=provider._post("/chat/completions",{"model":provider.model,"messages":messages,"n":1,"max_tokens":max_tokens})
    if not isinstance(row,dict):raise ValueError("Invalid response")
    choices,usage,model=row.get("choices"),row.get("usage"),row.get("model")
    if not isinstance(choices,list) or len(choices)!=1 or not isinstance(choices[0],dict) or choices[0].get("finish_reason")!="stop" or not isinstance(usage,dict) or not isinstance(model,str) or not 1<=len(model)<=128:raise ValueError("Incomplete response")
    message=choices[0].get("message")
    if not isinstance(message,dict) or message.get("refusal") or not isinstance(message.get("content"),str) or len(message["content"].encode())>262144:raise ValueError("Invalid message")
    values=[usage.get(k) for k in ("prompt_tokens","completion_tokens","total_tokens")]
    if any(type(v) is not int or not 0<=v<=10**9 for v in values) or values[0]+values[1]!=values[2]:raise ValueError("Invalid usage")
    return CompletionResult(message["content"],model,*values)
