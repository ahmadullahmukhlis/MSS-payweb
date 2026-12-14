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
