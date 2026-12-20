import pytest
from pyweb.head import Head

def test_twitter_cards():
    html = str(Head(twitter={"card":"summary","title":"A & B"}).render())
    assert 'name="twitter:card" content="summary"' in html
    assert "A &amp; B" in html
    with pytest.raises(ValueError):
        Head(twitter={"image":"javascript:alert(1)"}).render()
