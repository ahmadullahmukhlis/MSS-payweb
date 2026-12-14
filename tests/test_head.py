import pytest
from jinja2 import Environment
from pyweb.head import Head

def test_render_safe_metadata():
    head = Head(title='<script>x</script>', canonical='https://example.org/a?x=1&y=2',
                open_graph={'title': '"hello"'}, alternate={'ps': 'https://example.org/ps'},
                structured_data=[{'name': '</script><script>x</script>'}])
    output = Environment(autoescape=True).from_string('{{ head.render() }}').render(head=head)
    assert '&lt;script&gt;x&lt;/script&gt;' in output
    assert 'x=1&amp;y=2' in output
    assert 'og:title' in output and 'hreflang="ps"' in output
    assert '\\u003c/script' in output
    assert output.count('</script>') == 1

@pytest.mark.parametrize('url', ['javascript:alert(1)', '//example.org', 'https://u:p@example.org', 'https://example.org/\n'])
def test_reject_bad_urls(url):
    with pytest.raises(ValueError):
        Head(canonical=url).render()

def test_instances_do_not_share_state():
    a, b = Head(), Head()
    a.open_graph['title'] = 'A'
    assert not b.open_graph
