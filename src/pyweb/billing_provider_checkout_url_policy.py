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

def validate_session_id(identity):
    import re
    if not isinstance(identity,str) or not re.fullmatch(r"cs_[A-Za-z0-9_]{1,252}",identity):
        raise ValueError("Invalid checkout session")
    return identity

def checkout_origin(url):
    if not isinstance(url,str) or not 1<=len(url)<=8192 or not url.isascii() or any(ord(c)<=32 or ord(c)==127 for c in url) or "\\" in url:
        raise ValueError("Invalid checkout URL")
    p=urlsplit(url)
    if p.scheme!="https" or p.netloc.lower() not in ("checkout.stripe.com","checkout.stripe.com:443"):
        raise ValueError("Unexpected checkout origin")
    return "https://checkout.stripe.com"

def strict_checkout(result):
    if not isinstance(result,dict):
        raise ValueError("Invalid checkout response")
    identity=validate_session_id(result.get("id"))
    url=result.get("url")
    checkout_origin(url)
    if not urlsplit(url).path.startswith("/"):
        raise ValueError("Missing checkout path")
    return {"id":identity,"url":url}

def checkout_report(result):
    row=strict_checkout(result)
    return {"valid":True,"origin":checkout_origin(row["url"])}

def require_checkout_identity(result,expected):
    row=strict_checkout(result)
    if row["id"]!=validate_session_id(expected):
        raise ValueError("Unexpected checkout identity")
    return row

def checkout_redirect(result):
    from starlette.responses import RedirectResponse
    return RedirectResponse(strict_checkout(result)["url"],status_code=303,headers={"Cache-Control":"no-store","Referrer-Policy":"no-referrer"})

def checkout_json(result):
    from starlette.responses import JSONResponse
    return JSONResponse(strict_checkout(result),headers={"Cache-Control":"no-store"})

class StrictCheckout(ValidatedCheckout):
    def create(self,*args,**kwargs):
        return strict_checkout(self.checkout.create(*args,**kwargs))

def validate_many(results):
    if not isinstance(results,(list,tuple)) or len(results)>100:
        raise ValueError("Invalid checkout response batch")
    rows=tuple(strict_checkout(row) for row in results)
    if len({row["id"] for row in rows})!=len(rows):
        raise ValueError("Duplicate checkout identity")
    return rows

def checkout_origin_report(results):
    rows=validate_many(results)
    return {"count":len(rows),"origins":tuple(sorted({checkout_origin(row["url"]) for row in rows}))}
