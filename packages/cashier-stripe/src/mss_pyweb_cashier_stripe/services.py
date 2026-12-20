"""Explicit lifecycle management of provider-specific billing service clients."""
from pyweb.billing_advanced import StripeBilling
from pyweb.billing_drafts import DraftInvoices
from pyweb.billing_payment_intents import IntentBilling
from pyweb.billing_subscription_lifecycle import SubscriptionLifecycle
from pyweb.billing_meter_events import MeterBilling

class StripeServices:
    """Create services lazily; authorization remains in each core adapter."""
    _types={"billing":StripeBilling,"invoices":DraftInvoices,"intents":IntentBilling,"subscriptions":SubscriptionLifecycle,"meters":MeterBilling}
    def __init__(self,secret,authorize,*,success_url,cancel_url,api_version="2024-06-20"):
        if not isinstance(secret,str) or not secret or not callable(authorize):
            raise ValueError("Stripe credentials and authorization policy required")
        self._args=(secret,authorize)
        self._options={"success_url":success_url,"cancel_url":cancel_url,"api_version":api_version}
        self._instances={}
        self._closed=False
    def service(self,name,**options):
        if self._closed:raise RuntimeError("Stripe service scope closed")
        if name not in self._types:raise ValueError("Unknown Stripe service")
        if set(options)&set(self._options):raise ValueError("Cannot override scope configuration")
        if name in self._instances:
            if options:raise ValueError("Service already configured")
            return self._instances[name]
        instance=self._types[name](*self._args,**self._options,**options)
        self._instances[name]=instance
        return instance
    def close(self):
        self._closed=True
        errors=[]
        for name,instance in list(self._instances.items()):
            try:instance.close()
            except Exception as exc:errors.append(exc)
            finally:self._instances.pop(name,None)
        if errors:raise RuntimeError("Stripe service cleanup failed") from errors[0]
    def __enter__(self):
        if self._closed:raise RuntimeError("Stripe service scope closed")
        return self
    def __exit__(self,*args):
        self.close()
