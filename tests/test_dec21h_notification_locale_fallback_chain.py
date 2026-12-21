from pyweb.notification_locale_selection import locale_key, locale_catalog, locale_chain, match_locale, resolve_locale_preferences, locale_language_groups, locale_resolution_report, locale_missing, locale_changes, localized_payload

def test_locale_key():
    assert locale_key('ps_AF')=='ps-af'


def test_locale_catalog():
    assert locale_catalog(['ps-AF'])=={'ps-af':'ps-AF'}


def test_locale_chain():
    assert locale_chain('zh-Hant-TW')==('zh-hant-tw','zh-hant','zh')


def test_match_locale():
    assert match_locale('ps-AF',['ps'])=='ps'


def test_resolve_locale_preferences():
    assert resolve_locale_preferences(['fr','ps-AF'],['en','ps'],default='en')=='ps'


def test_locale_language_groups():
    assert locale_language_groups(['en','en-US'])=={'en':('en','en-US')}


def test_locale_resolution_report():
    assert locale_resolution_report('ps-AF',['ps','en'],default='en')['reason']=='parent'


def test_locale_missing():
    assert locale_missing(['ps','en'],['en'])==('ps',)


def test_locale_changes():
    assert locale_changes(['en'],['en','ps'])['added']==('ps',)


def test_localized_payload():
    assert localized_payload({'en':'Hello','ps':'Salam'},['ps-AF'],default='en')['payload']=='Salam'
