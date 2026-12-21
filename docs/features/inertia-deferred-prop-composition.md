# Add inertia deferred prop composition

API module: `pyweb.inertia_deferred_group_contract`.

- `add_deferred_prop(groups,group,name,loader)`: `group_inventory(add_deferred_prop(g,'main','b',lambda:2))=={'main':('a','b')}`.
- `remove_deferred_prop(groups,name)`: `remove_deferred_prop(g,'a')=={}`.
- `move_deferred_prop(groups,name,target)`: `group_inventory(move_deferred_prop(g,'a','other'))=={'other':('a',)}`.
- `rename_deferred_group(groups,old,new)`: `group_inventory(rename_deferred_group(g,'main','other'))=={'other':('a',)}`.
- `merge_deferred_groups(*groups,max_total=100)`: `group_inventory(merge_deferred_groups(g,{'main':{'b':lambda:2}}))=={'main':('a','b')}`.
- `map_deferred_loader(groups,name,transform)`: `map_deferred_loader(g,'a',lambda v:v+1)['main']['a']()==2`.
- `resolve_deferred_group(groups,group)`: `resolve_deferred_group(g,'main')=={'a':1}`.
- `resolve_deferred_props(groups,names)`: `resolve_deferred_props(g,['a'])=={'a':1}`.
- `deferred_provider(groups)`: `tuple(deferred_provider(g)(None))==('a',)`.
- `deferred_selection_report(groups,names)`: `deferred_selection_report(g,['a'])['excluded']==()`.

CI execution required before release.
