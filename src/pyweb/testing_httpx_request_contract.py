from dataclasses import dataclass
import httpx
@dataclass(frozen=True)
class ExpectedRequest:
    method:str
    path:str
    response_status:int=200
    response_json:object=None
class ContractTransport(httpx.MockTransport):
    def __init__(self,expected):
        self.expected=list(expected)
        super().__init__(self._respond)
    def _respond(self,request):
        if not self.expected:raise AssertionError("Unexpected outbound request")
        row=self.expected[0]
        if request.method!=row.method or request.url.path!=row.path:raise AssertionError("Outbound request contract mismatch")
        self.expected.pop(0)
        return httpx.Response(row.response_status,json=row.response_json)
    def verify(self):
        if self.expected:raise AssertionError("Expected outbound requests not completed")
