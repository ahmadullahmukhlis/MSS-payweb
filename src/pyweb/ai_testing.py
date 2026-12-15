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
