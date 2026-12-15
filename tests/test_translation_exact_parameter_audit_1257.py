from pyweb.localization import Translator

def test_missing_translation_parameters(tmp_path):
    (tmp_path/"en.json").write_text('{"greeting":"Hello :name, :count items for :name"}',encoding="utf-8")
    translator=Translator(tmp_path)
    assert translator.missing_parameters("greeting",name="A")==["count"]
    assert translator.missing_parameters("greeting",name=None,count=0)==[]
    assert translator.missing_parameters("unknown")==[]
