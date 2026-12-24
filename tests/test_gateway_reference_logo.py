import hashlib
import pytest
from pyweb.scaffold import frontend


@pytest.mark.parametrize("kind", ["angular", "react", "vue", "svelte", "vanilla", "next", "nuxt"])
def test_gateway_reference_logo(tmp_path, kind):
    frontend(tmp_path, kind)
    public = tmp_path / "frontend/public"
    logo = (public / "mss-logo.png").read_bytes()
    blob = b"blob " + str(len(logo)).encode() + b"\0" + logo
    assert hashlib.sha1(blob).hexdigest() == "b2b18661723d8acf19a50199b950229ab8ef666d"
    assert not (public / "mss-reference-logo.b64").exists()
