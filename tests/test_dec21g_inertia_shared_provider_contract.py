from pyweb.inertia_shared_prop_pipeline import SharedProps
from pyweb.inertia_shared_prop_pipeline import validated_provider, default_provider, transform_provider, exclude_provider, rename_provider, authorized_provider, bounded_json_provider, fallback_provider, provider_contract_report, merge_page_props

def test_validated_provider():
    assert validated_provider(lambda r:{'a':1},{'a':lambda v:type(v) is int},required=['a'])(None)=={'a':1}


def test_default_provider():
    assert default_provider({'a':1})(None)=={'a':1}


def test_transform_provider():
    assert transform_provider(lambda r:{'a':1},{'a':str})(None)=={'a':'1'}


def test_exclude_provider():
    assert exclude_provider(lambda r:{'a':1,'b':2},['b'])(None)=={'a':1}


def test_rename_provider():
    assert rename_provider(lambda r:{'a':1},{'a':'b'})(None)=={'b':1}


def test_authorized_provider():
    assert authorized_provider(lambda r:{'secret':1},lambda r:False)(None)=={}


def test_bounded_json_provider():
    assert bounded_json_provider(lambda r:{'a':1})(None)=={'a':1}


def test_fallback_provider():
    assert fallback_provider(lambda r:{'a':2},{'a':1,'b':3})(None)=={'a':2,'b':3}


def test_provider_contract_report():
    assert provider_contract_report(lambda r:{'a':1},None,allowed=['b'],required=['b'])=={'missing':('b',),'unexpected':('a',)}


def test_merge_page_props():
    assert merge_page_props(SharedProps([lambda r:{'a':1}]),None,{'b':2})=={'a':1,'b':2}
