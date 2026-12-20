import json
import pytest
from pyweb.localization import Translator

def test_coverage_many(tmp_path):
    (tmp_path/"en.json").write_text(json.dumps({"a":"A","b":"B"}))
    (tmp_path/"fr.json").write_text(json.dumps({"a":"Un"}))
    t=Translator(tmp_path)
    assert t.coverage_many(["fr","en"])["fr"]["missing"]==["b"]
    with pytest.raises(ValueError):
        t.coverage_many(["fr","FR"])
