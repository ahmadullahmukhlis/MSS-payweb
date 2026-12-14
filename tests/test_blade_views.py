from markupsafe import Markup
from pyweb.blade_components import Components,attributes
from pyweb.blade_views import ComponentViews
def test_component_in_view_and_attribute_escape(tmp_path):
    c=Components()
    c.register("Card","<div {{ attrs }}>{{ title }}</div>",props=["title"])
    (tmp_path/"home.html").write_text("{{ component('Card',props={'title':title},attrs={'title':title}) }}")
    response=ComponentViews(tmp_path,c).render("home.html",title="<script>")
    assert b"<div " in response.body and b"<script>" not in response.body
    assert "&#34;" in str(attributes({"title":Markup('" onclick="evil')}))
