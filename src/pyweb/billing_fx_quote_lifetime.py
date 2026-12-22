"""Validate an already trusted FX quote before exact minor-unit conversion."""
from dataclasses import dataclass
import re
from .billing_currency_conversion_quote import convert_minor

@dataclass(frozen=True)
class FXQuote:
    source: str
    target: str
    rate: str
    issued: int
    expires: int
    source_digits: int=2
    target_digits: int=2

def convert_quote(quote,amount,*,source,target,now,max_lifetime=300,max_age=None,max_target_minor=None):
    if not isinstance(quote,FXQuote) or any(not isinstance(c,str) or not re.fullmatch(r"[A-Z]{3}",c) for c in (source,target,quote.source,quote.target)):
        raise ValueError("Invalid currency pair")
    if source!=quote.source or target!=quote.target or source==target:
        raise ValueError("Quote currency mismatch")
    if any(type(v) is not int for v in (quote.issued,quote.expires,now,max_lifetime)) or not 1<=max_lifetime<=86400 or not 0<=quote.issued<=now<quote.expires or not 1<=quote.expires-quote.issued<=max_lifetime:
        raise ValueError("Quote outside validity window")
    if max_age is not None and (type(max_age) is not int or not 0<=max_age<=86400):
        raise ValueError("Invalid quote age limit")
    if max_target_minor is not None and (type(max_target_minor) is not int or not 0<=max_target_minor<=10**30):
        raise ValueError("Invalid target amount limit")
    if max_age is not None and now-quote.issued>max_age:
        raise ValueError("Quote too old")
    result=convert_minor(amount,quote.rate,source_digits=quote.source_digits,target_digits=quote.target_digits)
    if max_target_minor is not None and abs(result)>max_target_minor:
        raise ValueError("Target amount exceeds ceiling")
    return result


def convert_quote_batch(quote,amounts,*,source,target,now,max_total_minor=None,maximum=100,**policy):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000 or isinstance(amounts,(str,bytes)):
        raise ValueError("Invalid batch policy")
    if max_total_minor is not None and (type(max_total_minor) is not int or max_total_minor<0):raise ValueError("Invalid total ceiling")
    items=tuple(islice(amounts,maximum+1))
    if not items or len(items)>maximum:raise ValueError("Invalid batch size")
    converted=tuple(convert_quote(quote,item,source=source,target=target,now=now,**policy) for item in items)
    if max_total_minor is not None and sum(map(abs,converted))>max_total_minor:raise ValueError("Batch exceeds ceiling")
    return converted

def quote_lifetime(quote):
    if not isinstance(quote,FXQuote) or type(quote.issued) is not int or type(quote.expires) is not int or not 0<=quote.issued<quote.expires: raise ValueError('Invalid quote window')
    return quote.expires-quote.issued

def quote_state(quote,now):
    quote_lifetime(quote)
    if type(now) is not int or now<0: raise ValueError('Invalid time')
    return 'pending' if now<quote.issued else 'expired' if now>=quote.expires else 'active'

def quote_age(quote,now):
    if quote_state(quote,now)=='pending': return None
    return now-quote.issued

def quote_remaining(quote,now):
    quote_state(quote,now)
    return max(0,quote.expires-max(quote.issued,now))

def quote_pair(quote):
    if not isinstance(quote,FXQuote) or any(not isinstance(v,str) or not re.fullmatch(r'[A-Z]{3}',v) for v in (quote.source,quote.target)) or quote.source==quote.target: raise ValueError('Invalid pair')
    return quote.source,quote.target

def quote_require_active(quote,now,**policy):
    source,target=quote_pair(quote)
    convert_quote(quote,0,source=source,target=target,now=now,**policy)
    return quote

def quote_document(quote):
    from dataclasses import asdict
    quote_pair(quote);quote_lifetime(quote)
    return asdict(quote)

def quote_from_document(document):
    if not isinstance(document,dict) or set(document)!={'source','target','rate','issued','expires','source_digits','target_digits'}: raise ValueError('Invalid quote document')
    quote=FXQuote(**document);quote_require_active(quote,quote.issued,max_lifetime=86400)
    return quote

def quote_conversion_report(quote,amount,*,now,**policy):
    source,target=quote_pair(quote);value=convert_quote(quote,amount,source=source,target=target,now=now,**policy)
    return {'source':source,'target':target,'source_minor':amount,'target_minor':value,'remaining_seconds':quote_remaining(quote,now)}

def quote_batch_report(quote,amounts,*,now,**policy):
    source,target=quote_pair(quote);rows=convert_quote_batch(quote,amounts,source=source,target=target,now=now,**policy)
    return {'converted':rows,'net_minor':sum(rows),'absolute_minor':sum(map(abs,rows)),'currency':target}

def quote_signing_key(key):
    if not isinstance(key,bytes) or len(key)<32:raise ValueError("Invalid signing key")
    return key

def quote_context(context):
    if not isinstance(context,str) or not 1<=len(context)<=200 or any(ord(c)<32 for c in context):raise ValueError("Invalid context")
    return context

def quote_signed_payload(quote,context):
    import json
    return json.dumps({"version":1,"context":quote_context(context),"quote":quote_document(quote)},sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()

def quote_signature(quote,context,key):
    import hmac
    return hmac.new(quote_signing_key(key),quote_signed_payload(quote,context),"sha256").hexdigest()

def quote_signed_document(quote,context,key):
    return {"context":quote_context(context),"quote":quote_document(quote),"signature":quote_signature(quote,context,key)}

def quote_verify_document(document,context,key):
    import hmac
    if not isinstance(document,dict) or set(document)!={"context","quote","signature"} or document["context"]!=quote_context(context):raise ValueError("Invalid envelope")
    signature=document["signature"]
    if not isinstance(signature,str) or not re.fullmatch(r"[a-f0-9]{64}",signature):raise ValueError("Invalid signature")
    quote=quote_from_document(document["quote"])
    if not hmac.compare_digest(signature,quote_signature(quote,context,key)):raise ValueError("Invalid signature")
    return quote

def quote_verify_active(document,context,key,now,**policy):
    return quote_require_active(quote_verify_document(document,context,key),now,**policy)

def convert_signed_quote(document,context,key,amount,**policy):
    return convert_quote(quote_verify_document(document,context,key),amount,**policy)

def signed_quote_batch(document,context,key,amounts,**policy):
    return convert_quote_batch(quote_verify_document(document,context,key),amounts,**policy)

def signed_quote_preview(document,context,key,amount,*,now,actor,authorize,**policy):
    if actor is None or not callable(authorize) or authorize(actor,context) is not True:raise PermissionError("Quote denied")
    return quote_conversion_report(quote_verify_document(document,context,key),amount,now=now,**policy)
