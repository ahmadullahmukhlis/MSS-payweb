# nested-data

Opt-in helpers in `pyweb.nested_data`.

- `get_path`: `get_path(D,'a.b')==1`
- `has_path`: `has_path(D,'a.c')`
- `set_path`: `set_path(D,'a.b',2)['a']['b']==2 and D['a']['b']==1`
- `forget_path`: `not has_path(forget_path(D,'a.b'),'a.b')`
- `pull_path`: `pull_path(D,'a.b')[0]==1`
- `only_paths`: `only_paths(D,['a.b'])=={'a':{'b':1}}`
- `except_paths`: `except_paths(D,['a.c'])=={'a':{'b':1}}`
- `flatten_paths`: `flatten_paths(D)=={'a.b':1,'a.c':None}`
- `expand_paths`: `expand_paths({'a.b':1})=={'a':{'b':1}}`
- `merge_deep`: `merge_deep(D,{'a':{'d':3}})['a']['b']==1`
- `default_path`: `default_path(D,'a.c',9)==D`
- `rename_path`: `rename_path(D,'a.b','x')['x']==1`

Run `python -m pytest -q tests/test_nested_data.py`. Tests not executed. Money helpers do not infer currency scales or local tax law; calendar business days use caller-provided holidays.
