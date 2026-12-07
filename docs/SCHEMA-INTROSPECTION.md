# schema-introspection

Explicit opt-in helpers in `pyweb.schema_introspection`.

- `table_names`: `table_names(db)==['child','parent']`
- `view_names`: `view_names(db)==['v_child']`
- `table_exists`: `table_exists(db,'parent')`
- `view_exists`: `view_exists(db,'v_child')`
- `columns`: `columns(db,'parent')[0]['name']=='id'`
- `column_names`: `column_names(db,'child')==['id','parent_id','label']`
- `column_exists`: `not column_exists(db,'child','missing')`
- `primary_key`: `primary_key(db,'parent')==['id']`
- `foreign_keys`: `foreign_keys(db,'child')[0]['referred_table']=='parent'`
- `unique_constraints`: `unique_constraints(db,'child')[0]['column_names']==['label']`
- `indexes`: `indexes(db,'child')[0]['name']=='ix_child_parent'`
- `schema_snapshot`: `schema_snapshot(db)['child']['primary_key']==['id']`

Run `python -m pytest -q tests/test_schema_introspection.py`. Tests not executed. Network classification is not an SSRF defense or authorization policy; CSV escaping is not a universal spreadsheet security guarantee.
