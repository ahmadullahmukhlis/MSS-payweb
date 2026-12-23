
import pytest
from pyweb.head import Head

def test_metadata_composition():
    h=Head().with_title("<title>").with_canonical("https://example.test")
    h.with_robots("noindex","nofollow")
    h.with_open_graph_many({"title":"Title","image":"https://example.test/a.png"})
    h.with_alternates({"en":"https://example.test/en","fr":"https://example.test/fr"})
    h.with_twitter("card","summary")
    h.with_preconnect("https://example.test")
    clone=h.clone()
    assert "&lt;title&gt;" in clone.render_bounded()
    clone.without_canonical().without_open_graph("image").without_twitter("card").without_alternates("fr").clear_resource_hints()
    rendered=clone.render()
    assert "canonical" not in rendered and "og:image" not in rendered and "twitter:card" not in rendered and 'hreflang="fr"' not in rendered and "preconnect" not in rendered
    assert "canonical" in h.render()
    with pytest.raises(ValueError):
        h.with_robots("index","noindex")
    with pytest.raises(ValueError):
        h.with_open_graph_many({"title":"changed","image":"javascript:bad"})
    assert h.open_graph["title"]=="Title"
    with pytest.raises(ValueError):
        h.render_bounded(maximum_bytes=1)
