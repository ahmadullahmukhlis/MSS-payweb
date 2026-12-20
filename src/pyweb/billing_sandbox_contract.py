"""Read-only Stripe test-mode contract verification; never creates or changes objects."""
import re
import httpx
from .billing_advanced import BillingError,identifier
from .billing_payment_intents import IntentBilling

class SandboxContract:
    def __init__(self,secret,*,client=None):
        if not isinstance(secret,str) or not re.fullmatch(r"(?:sk|rk)_test_[A-Za-z0-9_]{8,240}",secret):
            raise ValueError("Only Stripe test-mode keys are accepted")
        self.owned=client is None
        self.client=client if client is not None else httpx.Client(timeout=20,follow_redirects=False,trust_env=False)
        self.billing=IntentBilling(secret,lambda p,c,a:True,
            success_url="https://example.invalid/success",cancel_url="https://example.invalid/cancel",client=self.client)

    def close(self):
        if self.owned:self.client.close()

    def check(self,customer,payment,setup):
        # Validate every identifier before performing a request.
        identifier(customer,"cus");identifier(payment,"pi");identifier(setup,"seti")
        row=self.billing._call("GET","/customers/"+customer)
        if row.get("id")!=customer or row.get("deleted") is True or row.get("livemode") is not False:
            raise BillingError("Test customer contract failed")
        intent=self.billing._owned("/payment_intents",payment,"pi",customer)
        saved=self.billing._owned("/setup_intents",setup,"seti",customer)
        if intent.get("livemode") is not False or saved.get("livemode") is not False:
            raise BillingError("Test intent mode mismatch")
        # The existing serializer validates identifiers, ownership and states.
        self.billing._view(intent,customer,"payment")
        self.billing._view(saved,customer,"setup")
        if type(intent.get("amount")) is not int or intent["amount"]<=0 or not isinstance(intent.get("currency"),str) or not re.fullmatch(r"[a-z]{3}",intent["currency"]):
            raise BillingError("Test payment amount contract failed")
        return {"customer":True,"payment_intent":True,"setup_intent":True}

def validate_fixture(row):
    if not isinstance(row,dict) or set(row)!={"customer","payment","setup"}:raise ValueError("Invalid sandbox fixture")
    return {key:identifier(row[key],prefix) for key,prefix in (("customer","cus"),("payment","pi"),("setup","seti"))}

def validate_fixtures(rows):
    if not isinstance(rows,(tuple,list)) or not 1<=len(rows)<=20:raise ValueError("Invalid fixture selection")
    rows=tuple(validate_fixture(r) for r in rows)
    if len({tuple(r.values()) for r in rows})!=len(rows):raise ValueError("Duplicate fixture")
    return rows

def validate_check_result(result):
    if not isinstance(result,dict) or set(result)!={"customer","payment_intent","setup_intent"} or any(type(v) is not bool for v in result.values()):raise ValueError("Invalid contract result")
    return dict(result)

def check_fixture(contract,row):
    row=validate_fixture(row)
    return validate_check_result(contract.check(row["customer"],row["payment"],row["setup"]))

def fixture_result(result):
    result=validate_check_result(result)
    return {"passed":all(result.values()),"failed":tuple(k for k,v in result.items() if not v)}

def run_fixtures(contract,fixtures):
    rows=validate_fixtures(fixtures);results=[]
    for index,row in enumerate(rows):
        try:result=fixture_result(check_fixture(contract,row))
        except (BillingError,ValueError,httpx.HTTPError) as error:result={"passed":False,"error_type":type(error).__name__}
        results.append({"index":index,**result})
    return tuple(results)

def suite_report(results):
    rows=tuple(results)
    return {"count":len(rows),"passed":sum(r["passed"] is True for r in rows),"failed_indices":tuple(r["index"] for r in rows if r["passed"] is not True)}

def require_suite(results):
    report=suite_report(results)
    if not report["count"] or report["failed_indices"]:raise BillingError("Sandbox verification incomplete")
    return report

def sandbox_suite(secret,fixtures,*,client=None):
    rows=validate_fixtures(fixtures)
    contract=SandboxContract(secret,client=client)
    try:return suite_report(run_fixtures(contract,rows))
    finally:contract.close()

def fixture_inventory(fixtures):
    rows=validate_fixtures(fixtures)
    return {"fixtures":len(rows),"customers":len({r["customer"] for r in rows}),"payments":len({r["payment"] for r in rows}),"setups":len({r["setup"] for r in rows})}
