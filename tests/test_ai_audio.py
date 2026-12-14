import httpx,pytest
from pyweb.ai import OpenAICompatible
from pyweb.ai_audio import speech,transcribe
class Bytes(httpx.SyncByteStream):
    def __init__(self,data):self.data=data
    def __iter__(self):yield self.data
def test_media_operations_and_limits():
    def handler(request):
        assert request.headers["Authorization"]=="Bearer secret"
        if request.url.path.endswith("/speech"):
            return httpx.Response(200,headers={"content-type":"audio/mpeg"},stream=Bytes(b"audio"))
        assert b"audio.wav" in request.content and b"test-input" in request.content
        return httpx.Response(200,headers={"content-type":"application/json"},stream=Bytes(b'{"text":"hello"}'))
    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        p=OpenAICompatible("https://api.example.test/v1","secret","chat",client=c)
        assert speech(p,"hello",model="tts",voice="alloy")==b"audio"
        assert transcribe(p,b"test-input",model="whisper",language="ps")=="hello"
        with pytest.raises(ValueError):speech(p,"hello",model="tts",voice="alloy",max_bytes=2)
        with pytest.raises(ValueError):transcribe(p,b"test-input",model="whisper",format="../../secret")
