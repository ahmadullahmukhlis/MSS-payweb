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
