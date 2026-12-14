import json
import pytest
from pyweb.sail_search import overlay, write_overlay

def test_defaults_not_public_and_no_embedded_secret(tmp_path):
    config = overlay("getmeili/meilisearch:v1.12.0")
    assert "ports" not in config["services"]["search"]
    assert "PYWEB_MEILI_MASTER_KEY" in config["services"]["search"]["environment"]["MEILI_MASTER_KEY"]
    assert config["services"]["app"]["environment"]["MEILI_URL"] == "http://search:7700"
    path = write_overlay(tmp_path,"getmeili/meilisearch:v1.12.0",publish_port=17700)
    assert json.loads(path.read_text())["services"]["search"]["ports"] == ["127.0.0.1:17700:7700"]
    with pytest.raises(FileExistsError):
        write_overlay(tmp_path,"getmeili/meilisearch:v1.12.0")

@pytest.mark.parametrize("image",["latest","getmeili/meilisearch:latest","other/image:v1.2.3"])
def test_version_pin(image):
    with pytest.raises(ValueError):
        overlay(image)
