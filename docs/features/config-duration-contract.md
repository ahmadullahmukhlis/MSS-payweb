# Add config duration contract

Python-native API in `pyweb.config_duration_values`.

- `parse_duration(value)`: example assertion `parse_duration('1h30m')==5400`.
- `duration_range(value,*,minimum=0,maximum=31536000)`: example assertion `duration_range('5m',minimum='1m',maximum='10m')==300`.
- `format_duration(value)`: example assertion `format_duration(90061)=='1d1h1m1s'`.
- `duration_delta(value)`: example assertion `duration_delta('2m').total_seconds()==120`.
- `duration_from_delta(value)`: example assertion `duration_from_delta(duration_delta('2m'))==120`.
- `duration_fields(values,fields)`: example assertion `duration_fields({'ttl':'2h'},['ttl'])=={'ttl':7200}`.
- `duration_sum(values)`: example assertion `duration_sum(['1h','30m'])==5400`.
- `duration_multiple(value,interval)`: example assertion `duration_multiple('1h','15m')`.
- `duration_ceil(value,interval)`: example assertion `duration_ceil('61s','1m')==120`.
- `duration_deadline(start,value)`: example assertion `duration_deadline(__import__('datetime').datetime(2026,1,1,tzinfo=__import__('datetime').timezone.utc),'1h').hour==1`.

Tests are included; CI execution is required before release.
