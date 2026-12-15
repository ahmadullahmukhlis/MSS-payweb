from pyweb.localization import Translator

def test_exact_translation(tmp_path):
    (tmp_path/"en.json").write_text('{"greeting":"Hello :name"}',encoding="utf-8")
    (tmp_path/"ps.json").write_text('{"welcome":"Welcome :name"}',encoding="utf-8")
    translator=Translator(tmp_path)
    assert translator.get_exact("greeting",locale="ps")=="greeting"
    assert translator.get("greeting",locale="ps",name="A")=="Hello A"
    assert translator.get_exact("welcome",locale="ps",name="A")=="Welcome A"
