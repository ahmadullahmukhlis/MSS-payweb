from pyweb.sail_search import overlay

def test_optional_healthcheck():
    image = "getmeili/meilisearch:v1.12.0"
    assert "healthcheck" not in overlay(image)["services"]["search"]
    check = overlay(image, healthcheck=True)["services"]["search"]["healthcheck"]
    assert check["retries"] == 5
    assert check["test"][-1].endswith("/health")
