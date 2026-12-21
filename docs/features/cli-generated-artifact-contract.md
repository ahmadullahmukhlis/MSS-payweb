# Add cli generated artifact contract

API module: `pyweb.cli_generated_output`.

- `generated_inventory(paths,*,root,maximum=1000)`
- `generated_report(paths,*,root,maximum=1000)`
- `require_generated(paths,*,root,maximum=1000)`
- `generated_sizes(paths,*,root,maximum=1000)`
- `generated_digests(paths,*,root,maximum=1000,max_bytes=10485760)`
- `generated_by_suffix(paths,*,root)`
- `generated_diff(previous,current,*,root)`
- `generated_json(paths,*,root)`
- `show_checked_generated(paths,*,root,as_json=False,stream=None,color_mode=None)`
- `generated_manifest(paths,*,root,max_bytes=10485760)`

See regression tests for usage. CI execution pending.
