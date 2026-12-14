import pytest
from markupsafe import Markup
from pyweb.blade_components import Components,attributes

def test_named_slots_and_attributes_escape():
    c=Components()
    c.register("card",'<article {{ attrs }}><h2>{{ title }}</h2>{{ slots.body }}</article>',props=["title"],slots=["body"])
    result=c.render("card",props={"title":"<script>"},slots={"body":"<img>"},attrs={"class":'x" onclick="bad'})
    assert "&lt;script&gt;" in result and "&lt;img&gt;" in result
    assert 'onclick="bad' not in result
    assert "<b>safe</b>" in c.render("card",props={"title":"ok"},slots={"body":Markup("<b>safe</b>")})
    with pytest.raises(ValueError): attributes({"onclick":"bad"})
    with pytest.raises(ValueError): c.render("card",props={"unknown":"x"})
