# http-cache-policy

Opt-in APIs in `pyweb.http_cache_policy`. JSON query behavior depends on database dialect; URL helpers are not a comprehensive redirect or SSRF policy; cache helpers do not set response headers automatically.

- `parse_directives`: `parse_directives('public, max-age=30')=={'public':True,'max-age':'30'}`
- `age_seconds`: `age_seconds('30')==30`
- `public_cache`: `public_cache(30)=='public, max-age=30'`
- `private_cache`: `private_cache(0)=='private, max-age=0'`
- `no_store`: `no_store()=='no-store'`
- `no_cache`: `no_cache()=='no-cache'`
- `immutable_cache`: `immutable_cache(5).endswith('immutable')`
- `stale_while_revalidate`: `stale_while_revalidate(5,10).endswith('=10')`
- `stale_if_error`: `stale_if_error(5,9).endswith('=9')`
- `shared_cache`: `shared_cache(5,8).endswith('s-maxage=8')`
- `freshness_remaining`: `freshness_remaining(5,8)==0`
- `vary_header`: `vary_header('Accept','accept','Origin')=='accept, origin'`

Run `python -m pytest -q tests/test_http_cache_policy.py`.
