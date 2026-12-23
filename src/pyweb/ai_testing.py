"""Deterministic local provider test double; never calls a remote service."""
from collections import deque
from copy import deepcopy
import math
class FakeProvider:
    def __init__(self,*,completions=(),embeddings=()):
        self._completions=deque(completions)
        self._embeddings=deque(embeddings)
        self.completion_calls=[]
        self.embedding_calls=[]
    def complete(self,messages):
        self.completion_calls.append(deepcopy(messages))
        if not self._completions:raise AssertionError("Unexpected completion request")
        result=self._completions.popleft()
        if isinstance(result,Exception):raise result
        if not isinstance(result,str):raise ValueError("Expected scripted text")
        return result
    def embed(self,text):
        self.embedding_calls.append(text)
        if not self._embeddings:raise AssertionError("Unexpected embedding request")
        result=self._embeddings.popleft()
        if isinstance(result,Exception):raise result
        if not isinstance(result,(list,tuple)) or not result or any(type(v) not in (int,float) or not math.isfinite(v) for v in result):
            raise ValueError("Expected finite scripted embedding")
        return list(result)
    def assert_consumed(self):
        if self._completions or self._embeddings:
            raise AssertionError("Unused scripted provider responses")
    def assert_completion(self,index,messages):
        if type(index) is not int or not 0<=index<len(self.completion_calls):
            raise AssertionError("Completion call not recorded")
        if self.completion_calls[index]!=messages:
            raise AssertionError("Unexpected completion messages")

    def queue_completion(self,result):
        if not isinstance(result,(str,Exception)) or len(self._completions)>=1000: raise ValueError('Invalid completion script')
        self._completions.append(result)
        return self

    def queue_embedding(self,result):
        if not isinstance(result,Exception) and (not isinstance(result,(list,tuple)) or not result or len(result)>4096 or any(type(v) not in (int,float) or not math.isfinite(v) for v in result)): raise ValueError('Invalid embedding script')
        if len(self._embeddings)>=1000: raise ValueError('Too many embeddings')
        self._embeddings.append(deepcopy(result) if not isinstance(result,Exception) else result)
        return self

    def pending_completions(self):
        return len(self._completions)

    def pending_embeddings(self):
        return len(self._embeddings)

    def assert_embedding(self,index,text):
        if type(index) is not int or not 0<=index<len(self.embedding_calls) or self.embedding_calls[index]!=text: raise AssertionError('Unexpected embedding request')

    def assert_completion_count(self,count):
        if type(count) is not int or count<0: raise ValueError('Invalid count')
        if len(self.completion_calls)!=count: raise AssertionError('Unexpected completion count')

    def assert_embedding_count(self,count):
        if type(count) is not int or count<0: raise ValueError('Invalid count')
        if len(self.embedding_calls)!=count: raise AssertionError('Unexpected embedding count')

    def snapshot(self):
        return {'completions':deepcopy(self.completion_calls),'embeddings':deepcopy(self.embedding_calls)}

    def reset_calls(self):
        self.completion_calls.clear();self.embedding_calls.clear()

    def assert_no_calls(self):
        if self.completion_calls or self.embedding_calls: raise AssertionError('Unexpected provider calls')

    def queue_completions(self,results):
        if not isinstance(results,(list,tuple)) or len(self._completions)+len(results)>1000 or any(not isinstance(r,(str,Exception)) for r in results):
            raise ValueError("Invalid completion batch")
        self._completions.extend(results)
        return self

    def queue_embeddings(self,results):
        if not isinstance(results,(list,tuple)) or len(self._embeddings)+len(results)>1000:
            raise ValueError("Invalid embedding batch")
        pending=FakeProvider()
        for result in results:
            pending.queue_embedding(result)
        self._embeddings.extend(pending._embeddings)
        return self

    def assert_completion_roles(self,index,roles):
        if type(index) is not int or not 0<=index<len(self.completion_calls):
            raise AssertionError("Completion call not recorded")
        if tuple(m["role"] for m in self.completion_calls[index])!=tuple(roles):
            raise AssertionError("Unexpected conversation roles")

    def assert_completion_contains(self,index,text,*,role=None):
        if type(index) is not int or not 0<=index<len(self.completion_calls):
            raise AssertionError("Completion call not recorded")
        if not isinstance(text,str) or not text:
            raise ValueError("Invalid text")
        if not any((role is None or m.get("role")==role) and isinstance(m.get("content"),str) and text in m["content"] for m in self.completion_calls[index]):
            raise AssertionError("Expected text missing")

    def assert_embedding_sequence(self,expected):
        if self.embedding_calls!=list(expected):
            raise AssertionError("Unexpected embedding sequence")

    def assert_completion_sequence(self,expected):
        if self.completion_calls!=list(expected):
            raise AssertionError("Unexpected completion sequence")

    def last_completion(self):
        return deepcopy(self.completion_calls[-1]) if self.completion_calls else None

    def last_embedding(self):
        return self.embedding_calls[-1] if self.embedding_calls else None

    def discard_pending(self):
        result={"completions":len(self._completions),"embeddings":len(self._embeddings)}
        self._completions.clear()
        self._embeddings.clear()
        return result

    def assert_pending(self,*,completions,embeddings):
        if any(type(n) is not int or n<0 for n in (completions,embeddings)):
            raise ValueError("Invalid pending count")
        if (self.pending_completions(),self.pending_embeddings())!=(completions,embeddings):
            raise AssertionError("Unexpected pending script")
