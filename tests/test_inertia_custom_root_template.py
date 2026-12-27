import json
from html import unescape
import re

import pytest
from starlette.requests import Request

from pyweb.inertia import Inertia


def request(inertia=False):
    return Request({"type": "http", "method": "GET", "path": "/",
                    "query_string": b"", "scheme": "http",
                    "server": ("localhost", 80),
                    "headers": [(b"x-inertia", b"true")] if inertia else []})


def test_custom_root_template_preserves_escaped_page_and_clone_settings():
    original = Inertia()
    custom = original.with_root_template(
        '<main data-brand="MSS" data-page="{{ page }}">{{ ssr }}</main>'
    ).with_version("2").with_asset("/new.js").with_shared(lambda req: {"shared": True})
    response = custom.render(request(), "Home", {"name": '<script>alert(1)</script>'})
    html = response.body.decode()
    assert 'data-brand="MSS"' in html
    assert '<script>alert(1)</script>' not in html
    page = json.loads(unescape(re.search(r'data-page="([^"]+)"', html).group(1)))
    assert page["props"]["name"] == '<script>alert(1)</script>'
    assert page["props"]["shared"] is True
    assert page["version"] == "2"
    assert 'data-brand="MSS"' not in original.render(request(), "Home").body.decode()


def test_custom_template_does_not_change_json_protocol():
    adapter = Inertia().with_root_template("<main>{{ page }}</main>")
    response = adapter.render(request(True), "Home")
    assert response.headers["x-inertia"] == "true"
    assert json.loads(response.body)["component"] == "Home"


@pytest.mark.parametrize("template", ["", "  ", 12])
def test_invalid_root_template(template):
    with pytest.raises(ValueError):
        Inertia(root_template=template)
