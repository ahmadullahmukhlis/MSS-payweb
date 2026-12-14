import httpx,pytest
from pyweb.ai import OpenAICompatible
from pyweb.ai_stream import stream_text
class Stream(httpx.SyncByteStream):
    def __init__(self,chunks):self.chunks=chunks
    def __iter__(self):yield from self.chunks
def provider(chunks,client):
    return OpenAICompatible("https://api.example.test/v1","secret","model",client=client)
def test_stream_split_frames_and_completion():
    frame=b'data: {"choices":[{"index":0,"delta":{"content":"hello"},"finish_reason":null}]}\n\n'
    end=b'data: {"choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n'
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,headers={"content-type":"text/event-stream"},stream=Stream([frame[:17],frame[17:],end])))) as c:
        p=provider([],c)
        assert list(stream_text(p,[{"role":"user","content":"hi"}]))==["hello"]
        with pytest.raises(ValueError):list(stream_text(p,[{"role":"user","content":"hi"}],max_bytes=10))
def test_incomplete_stream_rejected():
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,headers={"content-type":"text/event-stream"},stream=Stream([b"data: [DONE]\n"])))) as c:
        with pytest.raises(ValueError):list(stream_text(provider([],c),[{"role":"user","content":"hi"}]))
