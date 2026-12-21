# Add config choice constraints

API module: `pyweb.config_choice_list`.

- `choice_policy(allowed,*,required=(),maximum=100)`: `choice_policy(['a','b'],required=['a'])==(frozenset({'a','b'}),frozenset({'a'}))`.
- `require_choices(value,allowed,*,required=(),maximum=100)`: `require_choices('a,b',['a','b'],required=['a'])==('a','b')`.
- `format_choices(values,allowed,*,maximum=100)`: `format_choices(['b','a'],['a','b'])=='b,a'`.
- `choice_defaults(value,allowed,defaults=(),*,maximum=100)`: `choice_defaults(None,['a'],['a'])==('a',)`.
- `choice_aliases(value,aliases,allowed,*,maximum=100)`: `choice_aliases('old',{'old':'new'},['new'])==('new',)`.
- `choice_union(left,right,allowed,*,maximum=100)`: `choice_union('a','b',['a','b'])=='a,b'`.
- `choice_exclusive(value,allowed,groups,*,maximum=100)`: `choice_exclusive('a',['a','b'],[['a','b']])==('a',)`.
- `choice_dependencies(value,allowed,dependencies,*,maximum=100)`: `choice_dependencies('a,b',['a','b'],{'a':['b']})==('a','b')`.
- `choice_fields(values,policies)`: `choice_fields({'m':'a'},{'m':{'allowed':['a']}})=={'m':('a',)}`.
- `choice_changes(before,after,allowed,*,maximum=100)`: `choice_changes('a','b',['a','b'])=={'added':('b',),'removed':('a',)}`.

CI execution required before release.
