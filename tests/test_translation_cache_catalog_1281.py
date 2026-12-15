from pyweb.localization import Translator

def test_cached_locales_snapshot(tmp_path):
    translator=Translator(tmp_path)
    assert translator.cached_locales()==()
    translator.catalog("ps_AF")
    translator.catalog("en")
    snapshot=translator.cached_locales()
    assert snapshot==("en","ps-af")
    translator.forget("en")
    assert snapshot==("en","ps-af")
    assert translator.cached_locales()==("ps-af",)
