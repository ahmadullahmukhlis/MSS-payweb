# file-integrity

Opt-in APIs in `pyweb.file_integrity`.

Trusted local paths and trusted expected digests only. Atomic replacement does not guarantee directory durability, preserve permissions, or defend against hostile directories.

- `digest_bytes`: `digest_bytes(b'a')==hashlib.sha256(b'a').hexdigest()`
- `digest_stream`: `digest_stream(io.BytesIO(b'a'))==digest_bytes(b'a')`
- `digest_file`: `digest_file(p)==digest_bytes(b'a')`
- `verify_bytes`: `verify_bytes(b'a',digest_bytes(b'a'))`
- `verify_file`: `verify_file(p,digest_bytes(b'a'))`
- `file_size`: `file_size(p)==1`
- `file_manifest`: `file_manifest([p])[0]['size']==1`
- `verify_manifest`: `verify_manifest(file_manifest([p]))`
- `atomic_write`: `atomic_write(p,b'b') is None and p.read_bytes()==b'b'`
- `atomic_text`: `atomic_text(p,'é') is None and p.read_text(encoding='utf-8')=='é'`
- `files_equal`: `files_equal(p,p)`
- `read_verified`: `read_verified(p,digest_bytes(b'a'))==b'a'`

Run `python -m pytest -q tests/test_file_integrity.py`.
