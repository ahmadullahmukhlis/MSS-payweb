from pyweb.localization import Translator

def test_translation_presence_and_targeted_reload(tmp_path):
    (tmp_path/"en.json").write_text('{"hello":"hello"}')
    file=tmp_path/"ps.json";file.write_text('{"local":"one"}')
    t=Translator(tmp_path)
    assert t.has("hello",locale="ps")
    assert not t.has("hello",locale="ps",fallback=False)
    assert t.get("local",locale="ps")=="one"
    file.write_text('{"local":"two"}')
    assert t.forget("ps")
    assert t.get("local",locale="ps")=="two"
    assert not t.forget("fa")
