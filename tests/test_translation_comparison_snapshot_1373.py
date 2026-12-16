from pyweb.localization import Translator

def test_parameter_comparison_reads_catalogs_under_lock(tmp_path,monkeypatch):
    (tmp_path/"en.json").write_text('{"hello":"Hello :name"}')
    (tmp_path/"ps.json").write_text('{"hello":"Hello :user"}')
    translator=Translator(tmp_path)
    original=translator.catalog
    def checked(locale):
        assert translator._lock._is_owned()
        return original(locale)
    monkeypatch.setattr(translator,"catalog",checked)
    assert translator.parameter_mismatches("ps")=={"hello":{"missing":["name"],"extra":["user"]}}
