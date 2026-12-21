# Add config port binding policy

API module: `pyweb.config_port_values`.

- `parse_port_list(value,*,maximum=1024,allow_zero=False)`: `parse_port_list('80, 443')==(80,443)`.
- `parse_port_spec(value,*,maximum=1024)`: `parse_port_spec('80,90-92')==(80,90,91,92)`.
- `format_port_spec(ports)`: `format_port_spec([80,81,443])=='80-81,443'`.
- `port_allowed(port,spec)`: `port_allowed(81,'80-82')`.
- `require_port(port,spec)`: `require_port(443,'443')==443`.
- `port_intersection(left,right)`: `port_intersection('80-82','81-83')==(81,82)`.
- `port_exclusion(allowed,denied)`: `port_exclusion('80-82','81')==(80,82)`.
- `port_fields(values,fields,*,distinct=False)`: `port_fields({'web':'80','tls':443},['web','tls'],distinct=True)=={'web':80,'tls':443}`.
- `port_collisions(values)`: `port_collisions({'a':80,'b':'80'})=={80:('a','b')}`.
- `allocate_ports(spec,*,used=(),count=1)`: `allocate_ports('80-83',used=[80],count=2)==(81,82)`.

CI execution required before release.
