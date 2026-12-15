from pyweb.localization import Translator

def test_translation_provenance(tmp_path):
    (tmp_path/"en.json").write_text('{"fallback":"English"}')
    (tmp_path/"ps.json").write_text('{"hello":"Hello"}')
    (tmp_path/"ps-af.json").write_text('{"local":"Local"}')
    t=Translator(tmp_path)
    assert t.source_locale("local",locale="ps-AF")=="ps-af"
    assert t.source_locale("hello",locale="ps-AF")=="ps"
    assert t.source_locale("fallback",locale="ps-AF")=="en"
    assert t.source_locale("absent",locale="ps-AF") is None
