# filesystem-paths

Opt-in APIs in `pyweb.filesystem_paths`.

Lexical and resolved path helpers for trusted roots. MIME guessing is not content validation. Path checks alone do not prevent symlink races in hostile directories.

- `normalize_relative`: `normalize_relative('a//b')=='a/b'`
- `filename`: `filename('a/b.txt')=='b.txt'`
- `stem`: `stem('a/b.txt')=='b'`
- `suffix`: `suffix('a.TXT')=='.txt'`
- `parent_path`: `parent_path('a/b.txt')=='a'`
- `join_relative`: `join_relative('a','b')=='a/b'`
- `replace_extension`: `replace_extension('a.txt','.csv')=='a.csv'`
- `has_extension`: `has_extension('a.TXT',['.txt'])`
- `guessed_media_type`: `guessed_media_type('a.txt')=='text/plain'`
- `is_hidden`: `is_hidden('a/.b')`
- `relative_depth`: `relative_depth('a/b')==2`
- `resolve_under`: `resolve_under('/tmp','a')==Path('/tmp/a').resolve()`

Run `python -m pytest -q tests/test_filesystem_paths.py`.
