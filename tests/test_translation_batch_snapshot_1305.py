from pyweb.localization import Translator

def test_translation_batch_holds_catalog_lock(tmp_path,monkeypatch):
    (tmp_path/"en.json").write_text('{"a":"A :name","b":"B :name"}',encoding="utf-8")
    translator=Translator(tmp_path)
    original=translator.get
    def checked(*args,**kwargs):
        assert translator._lock._is_owned()
        return original(*args,**kwargs)
    monkeypatch.setattr(translator,"get",checked)
    assert translator.get_many(["a","b"],name="X")=={"a":"A X","b":"B X"}
