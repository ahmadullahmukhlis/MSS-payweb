import base64,json,struct
import pytest,httpx
from pyweb.ai import OpenAICompatible
from pyweb.ai_image_generation import generate_png
class Stream(httpx.SyncByteStream):
    def __init__(self,data):self.data=data
    def __iter__(self):yield self.data
def test_image_response_is_bounded_and_no_remote_urls():
    png=b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"+struct.pack(">II",1024,1024)+b"\0"*9
    result={"data":[{"b64_json":base64.b64encode(png).decode()}]}
    def handler(r):
        assert json.loads(r.content)["output_format"]=="png"
        return httpx.Response(200,headers={"content-type":"application/json"},stream=Stream(json.dumps(result).encode()))
    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        p=OpenAICompatible("https://api.example.test/v1","secret","chat",client=c)
        assert generate_png(p,"a landscape",model="image-model")==png
        with pytest.raises(ValueError):generate_png(p,"a landscape",model="image-model",max_bytes=10)
        result["data"]=[{"url":"https://example.test/image.png"}]
        with pytest.raises(ValueError):generate_png(p,"a landscape",model="image-model")
