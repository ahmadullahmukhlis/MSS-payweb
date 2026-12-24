import pytest
from pyweb.http_client_origin_policy import OriginPolicy,origin_path_plan,origin_path_batch

BASE="https://example.test"

def test_generator_rules_and_methods_are_compiled_once():
    policy=OriginPolicy([BASE])
    rules=((BASE,"/api",iter(["GET"])) for _ in range(1))
    plan=origin_path_plan(policy,rules,(
        {"method":"GET","url":BASE+"/api/"+str(i)} for i in range(3)))
    assert len(plan)==3
    assert all(options["follow_redirects"] is False for _,_,options in plan)

def test_all_requests_checked_before_network_io():
    policy=OriginPolicy([BASE])
    calls=[]
    class Client:
        def request(self,*args,**options):calls.append(args)
    with pytest.raises(PermissionError):
        origin_path_batch(policy,iter([(BASE,"/api",["GET"])]),Client(),[
            {"method":"GET","url":BASE+"/api"},
            {"method":"GET","url":BASE+"/private"}])
    assert calls==[]

@pytest.mark.parametrize("headers",[
    {"Host":"other.test"},{"Proxy-Authorization":"secret"},
    {"X-App":"ok","x-app":"duplicate"},{"X-App":"bad\r\nheader"},
    {"X-App":"x"*65536},{"bad header":"value"}
])
def test_direct_and_checked_requests_share_header_policy(headers):
    policy=OriginPolicy([BASE])
    class Client:
        def request(self,*args,**options):pytest.fail("unexpected send")
    for send in (policy.request,policy.request_checked):
        with pytest.raises(ValueError):send(Client(),"GET",BASE,headers=headers)

def test_plan_copies_header_inventory():
    policy=OriginPolicy([BASE])
    headers={"X-App":"before"}
    plan=policy.request_plan([{"method":"GET","url":BASE,"headers":headers}])
    headers["X-App"]="after"
    assert plan[0][2]["headers"]=={"X-App":"before"}
