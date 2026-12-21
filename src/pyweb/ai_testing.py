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
