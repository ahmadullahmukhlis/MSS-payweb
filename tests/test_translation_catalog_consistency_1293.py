from pyweb.localization import Translator

def test_placeholder_resolution_holds_catalog_lock(tmp_path,monkeypatch):
    (tmp_path/"en.json").write_text('{"hello":"Hello :name"}',encoding="utf-8")
    translator=Translator(tmp_path)
    original=translator.source_locale
    def checked(*args,**kwargs):
        assert translator._lock._is_owned()
        return original(*args,**kwargs)
    monkeypatch.setattr(translator,"source_locale",checked)
    assert translator.parameters("hello",locale="ps")==["name"]
    assert translator.parameters("missing")==[]
