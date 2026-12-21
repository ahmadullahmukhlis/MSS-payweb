# Add config network allowlist

API module: `pyweb.config_ip_networks`.

- `network_strings(values)`: `network_strings(['192.0.2.0/24'])==('192.0.2.0/24',)`.
- `collapse_networks(values)`: `collapse_networks(['192.0.2.0/25','192.0.2.128/25'])==('192.0.2.0/24',)`.
- `network_overlaps(left,right)`: `network_overlaps('192.0.2.0/24','192.0.2.0/25')`.
- `require_address(address,values)`: `require_address('192.0.2.1',['192.0.2.0/24'])=='192.0.2.1'`.
- `network_contains(parent,child)`: `network_contains('192.0.2.0/24','192.0.2.0/25')`.
- `network_intersections(left,right)`: `network_intersections(['192.0.2.0/24'],['192.0.2.0/25'])==('192.0.2.0/25',)`.
- `network_exclude(values,excluded,*,maximum=1024)`: `network_exclude(['192.0.2.0/24'],['192.0.2.0/25'])==('192.0.2.128/25',)`.
- `address_policy(address,*,allowed,denied=())`: `not address_policy('192.0.2.1',allowed=['192.0.2.0/24'],denied=['192.0.2.1/32'])`.
- `network_address_count(values)`: `network_address_count(['192.0.2.0/24','192.0.2.0/25'])==256`.
- `network_fields(values,fields)`: `network_fields({'trusted':['192.0.2.0/24']},['trusted'])=={'trusted':('192.0.2.0/24',)}`.

CI execution required before release.
