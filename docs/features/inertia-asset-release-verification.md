# Add inertia asset release verification

API module: `pyweb.inertia_asset_version_manifest`.

- `read_version_manifest(path,*,maximum=1048576)`: `read_version_manifest(p)==m`.
- `manifest_entry(manifest,entry)`: `manifest_entry(m,'app')['file']=='assets/app.js'`.
- `asset_files(manifest,root)`: `asset_files(m,tmp_path)['/assets/app.js']==asset`.
- `missing_asset_files(manifest,root)`: `missing_asset_files(m,tmp_path)==()`.
- `require_asset_files(manifest,root)`: `len(require_asset_files(m,tmp_path))==1`.
- `asset_file_sizes(manifest,root,*,maximum=104857600)`: `asset_file_sizes(m,tmp_path)=={'/assets/app.js':3}`.
- `asset_integrity(manifest,root,*,maximum=104857600)`: `asset_integrity(m,tmp_path)['/assets/app.js']==__import__('hashlib').sha256(b'abc').hexdigest()`.
- `verify_integrity(manifest,root,expected,**limits)`: `verify_integrity(m,tmp_path,asset_integrity(m,tmp_path))`.
- `asset_release_diff(previous,current)`: `asset_release_diff(m,m)['unchanged']==('/assets/app.js',)`.
- `release_preflight(manifest,root,*,maximum=104857600)`: `release_preflight(m,tmp_path)['total_bytes']==3`.

CI execution required before release.
