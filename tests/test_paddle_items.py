import httpx,pytest,json
from pyweb.paddle_items import SubscriptionItems
def test_preview_and_apply_are_separate_permissions():
    c="ctm_"+"a"*26;s="sub_"+"b"*26;p="pri_"+"c"*26;calls=[]
    def provider(req):
        calls.append(req)
        if req.method=="PATCH":assert json.loads(req.content)["items"]==[{"price_id":p,"quantity":2}]
        return httpx.Response(200,json={"data":{"id":s,"customer_id":c,"status":"active","immediate_transaction":{"details":{"totals":{"total":"2000","tax":"200"}}}}}})
    with httpx.Client(transport=httpx.MockTransport(provider)) as client:
        service=SubscriptionItems("secret",{"pro":p},authorize=lambda u,c,a:a=="items:preview",client=client)
        assert service.change_items(1,c,s,[("pro",2)],proration="prorated_immediately")["immediate"]["total"]=="2000"
        assert calls[-1].url.path.endswith("/preview")
        with pytest.raises(PermissionError):service.change_items(1,c,s,[("pro",2)],proration="prorated_immediately",preview=False)
        with pytest.raises(ValueError):service.change_items(1,c,s,[("pro",True)],proration="do_not_bill")
        assert len(calls)==2
