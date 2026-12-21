# Add config storage byte contract

Python-native API in `pyweb.config_byte_quantities`.

- `quantity_range(value,*,minimum=0,maximum=2**63-1)`: example assertion `quantity_range('2MiB',maximum='3MiB')==2097152`.
- `format_quantity(value,*,binary=True)`: example assertion `format_quantity(2097152)=='2MiB'`.
- `quantity_sum(values)`: example assertion `quantity_sum(['1KiB','1B'])==1025`.
- `quantity_remaining(maximum,used)`: example assertion `quantity_remaining('2KiB','1KiB')==1024`.
- `quantity_fits(maximum,used,requested)`: example assertion `quantity_fits('1KiB',100,924)`.
- `quantity_fields(values,fields)`: example assertion `quantity_fields({'limit':'1KiB'},['limit'])=={'limit':1024}`.
- `quantity_chunks(value,chunk_size)`: example assertion `quantity_chunks(1025,'1KiB')==2`.
- `quantity_align(value,block_size,*,up=True)`: example assertion `quantity_align(1025,'1KiB')==2048`.
- `quantity_ratio(used,total)`: example assertion `quantity_ratio(1,4)==.25`.
- `quantity_partition(value,parts)`: example assertion `quantity_partition(10,3)==(4,3,3)`.

Tests are included; CI execution is required before release.
