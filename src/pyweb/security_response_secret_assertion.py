from itertools import islice
from urllib.parse import quote
from base64 import b64encode

def assert_no_secrets(response,secrets,*,encoded=False):
    if isinstance(secrets,(str,bytes)) or type(encoded) is not bool:raise ValueError("Invalid synthetic secret inventory")
    values=tuple(islice(secrets,101))
    if len(values)>100 or any(not isinstance(s,str) or not 1<=len(s)<=4096 for s in values):raise ValueError("Nonempty synthetic secret required")
    body=response.content
    headers=tuple(response.headers.values())
    for secret in values:
        variants={secret}
        if encoded:
            variants.add(quote(secret,safe=""))
            variants.add(b64encode(secret.encode()).decode("ascii"))
        if any(v.encode() in body or any(v in h for h in headers) for v in variants):raise AssertionError("Synthetic secret exposed")
    return response


def secret_variants(secret,*,encoded=True):
    if not isinstance(secret,str) or not 1<=len(secret)<=4096 or type(encoded) is not bool: raise ValueError('Invalid synthetic secret')
    import json
    from base64 import urlsafe_b64encode
    from urllib.parse import quote_plus
    rows={secret}
    if encoded:
        rows.update((quote(secret,safe=''),quote_plus(secret,safe=''),b64encode(secret.encode()).decode(),urlsafe_b64encode(secret.encode()).decode().rstrip('='),json.dumps(secret,ensure_ascii=True)[1:-1]))
    return tuple(sorted(rows))


def secret_locations(response,secrets,*,encoded=True):
    if isinstance(secrets,(str,bytes)): raise ValueError('Expected synthetic secrets')
    rows=tuple(islice(secrets,101))
    if len(rows)>100: raise ValueError('Secret count exceeded')
    body=False;headers=set()
    for secret in rows:
        for variant in secret_variants(secret,encoded=encoded):
            body=body or variant.encode() in response.content
            for name,value in response.headers.multi_items():
                if variant in value: headers.add(name.lower())
    return {'body':body,'headers':tuple(sorted(headers))}


def assert_private_response(response,secrets,*,encoded=True):
    report=secret_locations(response,secrets,encoded=encoded)
    if report['body'] or report['headers']: raise AssertionError('Synthetic secret exposed')
    return response


def assert_no_secret_headers(response,secrets,*,encoded=True):
    if secret_locations(response,secrets,encoded=encoded)['headers']: raise AssertionError('Synthetic secret in headers')
    return response


def assert_no_secret_body(response,secrets,*,encoded=True):
    if secret_locations(response,secrets,encoded=encoded)['body']: raise AssertionError('Synthetic secret in body')
    return response


def assert_no_store(response):
    if 'no-store' not in {v.strip().lower() for v in response.headers.get('cache-control','').split(',')}: raise AssertionError('Missing no-store')
    return response


def assert_sensitive_response(response,secrets,*,encoded=True):
    return assert_private_response(assert_no_store(response),secrets,encoded=encoded)


def assert_no_secret_redirect(response,secrets,*,encoded=True):
    locations=secret_locations(response,secrets,encoded=encoded)['headers']
    if 'location' in locations or 'x-inertia-location' in locations: raise AssertionError('Synthetic secret in redirect')
    return response


def assert_private_batch(responses,secrets,*,encoded=True,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000 or isinstance(secrets,(str,bytes)): raise ValueError('Invalid batch')
    rows=tuple(islice(responses,maximum+1));values=tuple(islice(secrets,101))
    if len(rows)>maximum or len(values)>100: raise ValueError('Batch exceeds budget')
    return tuple(assert_private_response(r,values,encoded=encoded) for r in rows)


def privacy_report(response,secrets,*,encoded=True):
    result=secret_locations(response,secrets,encoded=encoded)
    return {'safe':not result['body'] and not result['headers'],'body_exposed':result['body'],'header_count':len(result['headers'])}
