from pyweb.inertia_deferred_group_contract import group_inventory
from pyweb.inertia_deferred_group_contract import add_deferred_prop, remove_deferred_prop, move_deferred_prop, rename_deferred_group, merge_deferred_groups, map_deferred_loader, resolve_deferred_group, resolve_deferred_props, deferred_provider, deferred_selection_report

def test_add_deferred_prop():
    g={'main':{'a':lambda:1}}
    assert group_inventory(add_deferred_prop(g,'main','b',lambda:2))=={'main':('a','b')}


def test_remove_deferred_prop():
    g={'main':{'a':lambda:1}}
    assert remove_deferred_prop(g,'a')=={}


def test_move_deferred_prop():
    g={'main':{'a':lambda:1}}
    assert group_inventory(move_deferred_prop(g,'a','other'))=={'other':('a',)}


def test_rename_deferred_group():
    g={'main':{'a':lambda:1}}
    assert group_inventory(rename_deferred_group(g,'main','other'))=={'other':('a',)}


def test_merge_deferred_groups():
    g={'main':{'a':lambda:1}}
    assert group_inventory(merge_deferred_groups(g,{'main':{'b':lambda:2}}))=={'main':('a','b')}


def test_map_deferred_loader():
    g={'main':{'a':lambda:1}}
    assert map_deferred_loader(g,'a',lambda v:v+1)['main']['a']()==2


def test_resolve_deferred_group():
    g={'main':{'a':lambda:1}}
    assert resolve_deferred_group(g,'main')=={'a':1}


def test_resolve_deferred_props():
    g={'main':{'a':lambda:1}}
    assert resolve_deferred_props(g,['a'])=={'a':1}


def test_deferred_provider():
    g={'main':{'a':lambda:1}}
    assert tuple(deferred_provider(g)(None))==('a',)


def test_deferred_selection_report():
    g={'main':{'a':lambda:1}}
    assert deferred_selection_report(g,['a'])['excluded']==()
