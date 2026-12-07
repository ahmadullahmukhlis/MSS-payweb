# network-addresses

Explicit opt-in helpers in `pyweb.network_addresses`.

- `parse_address`: `str(parse_address('127.0.0.1'))=='127.0.0.1'`
- `parse_network`: `parse_network('10.0.0.0/24').prefixlen==24`
- `normalize_address`: `normalize_address('2001:0db8::1')=='2001:db8::1'`
- `normalize_network`: `normalize_network('10.0.0.5/24')=='10.0.0.0/24'`
- `address_version`: `address_version('::1')==6`
- `in_network`: `in_network('10.0.0.3','10.0.0.0/24')`
- `in_any_network`: `not in_any_network('10.0.1.3',['10.0.0.0/24'])`
- `is_loopback`: `is_loopback('::1')`
- `is_global`: `not is_global('127.0.0.1')`
- `overlaps`: `overlaps('10.0.0.0/24','10.0.0.0/25')`
- `network_bounds`: `network_bounds('10.0.0.0/30')==('10.0.0.0','10.0.0.3')`
- `collapse_networks`: `collapse_networks(['10.0.0.0/25','10.0.0.128/25'])==['10.0.0.0/24']`

Run `python -m pytest -q tests/test_network_addresses.py`. Tests not executed. Network classification is not an SSRF defense or authorization policy; CSV escaping is not a universal spreadsheet security guarantee.
