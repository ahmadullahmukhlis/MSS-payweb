import httpx

class CompletionFailover:
    def __init__(self,providers):
        self.providers=tuple(providers)
        if not 1<=len(self.providers)<=5 or any(not callable(getattr(p,"complete",None)) for p in self.providers):raise ValueError("Invalid providers")
    def complete(self,messages):
        for index,provider in enumerate(self.providers):
            try:return provider.complete(messages)
            except (httpx.ConnectError,httpx.ConnectTimeout,httpx.ReadTimeout,httpx.HTTPStatusError) as exc:
                if isinstance(exc,httpx.HTTPStatusError) and exc.response.status_code not in (429,502,503,504):raise
                if index==len(self.providers)-1:raise
    def embed(self,text):
        return self.providers[0].embed(text)
