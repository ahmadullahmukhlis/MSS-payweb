from pyweb.notification_locale_selection import *

def test_feature_1():
    assert locale_fallback_policy(['en','ps'],'en',{'fa':'ps'})['overrides']=={'fa':'ps'}

def test_feature_2():
    assert locale_policy_resolve('fa-AF',locale_fallback_policy(['en','ps'],'en',{'fa':'ps'}))=='ps'

def test_feature_3():
    assert locale_policy_preferences(['de','ps'],locale_fallback_policy(['en','ps'],'en',{}))=='ps'

def test_feature_4():
    assert locale_policy_report('ps-AF',locale_fallback_policy(['en','ps'],'en',{}))['reason']=='parent'

def test_feature_5():
    assert locale_policy_payload({'en':1,'ps':2},'ps',locale_fallback_policy(['en','ps'],'en',{}))['payload']==2

def test_feature_6():
    assert locale_policy_batch([('u','ps')],locale_fallback_policy(['en','ps'],'en',{}))['u']['locale']=='ps'

def test_feature_7():
    assert locale_policy_counts([('u','ps')],locale_fallback_policy(['en','ps'],'en',{}))=={'ps':1}

def test_feature_8():
    assert locale_policy_changes(locale_fallback_policy(['en','ps'],'en',{}),locale_fallback_policy(['en','ps'],'ps',{}))['default_changed']

def test_feature_9():
    assert locale_policy_render({'en':1},None,locale_fallback_policy(['en'],'en',{}),lambda v:v+1)['payload']==2

def test_feature_10():
    assert locale_policy_require_override(locale_fallback_policy(['en'],'en',{'ps':'en'}),'ps')=='en'
