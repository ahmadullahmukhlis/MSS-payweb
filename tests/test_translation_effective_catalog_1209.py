from pyweb.localization import Translator

def test_effective_catalog_precedence(tmp_path):
    for name,data in {"en":'{"a":"en","b":"en","c":"en"}',"ps":'{"a":"ps","b":"ps"}',"ps-af":'{"a":"local"}'}.items():
        (tmp_path/(name+".json")).write_text(data,encoding="utf-8")
    translator=Translator(tmp_path)
    result=translator.effective_catalog("ps-AF")
    assert result=={"a":"local","b":"ps","c":"en"}
    result["a"]="changed"
    assert translator.get("a",locale="ps-af")=="local"
