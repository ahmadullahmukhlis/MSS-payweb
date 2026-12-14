from urllib.parse import urlsplit
def validate_checkout(result):
    identity=result.get("id")
    url=result.get("url")
    if not isinstance(identity,str) or not identity.startswith("cs_") or len(identity)>255:raise ValueError("Invalid checkout session")
    if not isinstance(url,str) or any(ord(c)<=32 or ord(c)==127 for c in url) or "\\" in url:raise ValueError("Invalid checkout URL")
    p=urlsplit(url)
    if p.scheme!="https" or p.hostname!="checkout.stripe.com" or p.port not in (None,443) or p.username is not None or p.password is not None:raise ValueError("Unexpected checkout origin")
    return {"id":identity,"url":url}
class ValidatedCheckout:
    def __init__(self,checkout):self.checkout=checkout
    def create(self,*args,**kwargs):return validate_checkout(self.checkout.create(*args,**kwargs))
    def cancel(self,*args,**kwargs):return self.checkout.cancel(*args,**kwargs)
