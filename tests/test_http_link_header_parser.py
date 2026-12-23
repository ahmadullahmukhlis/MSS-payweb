import pytest
from pyweb.http_link_header_parser import parse_links, relation_target, same_origin_target


def test_multi_field_and_quoted_parameters():
    links = parse_links([
        '</items?a=1,2>; rel="NEXT alternate"; title="a,b; \\"quote\\"", </first>; rel=first',
        '</last>; rel=last',
    ])
    assert len(links) == 3
    assert links[0].relations == ("next", "alternate")
    assert dict(links[0].parameters)["title"] == 'a,b; "quote"'
    assert relation_target(links, "next") == "/items?a=1,2"
    assert relation_target(links, "prev") is None


@pytest.mark.parametrize("value", [
    '<a>; rel=next; REL=prev', '<a>; rel="unterminated',
    '<a>; rel=next,', '<a>; rel=', '<a b>; rel=next',
    '<a>; rel=next\r\nX: bad', '<a>; rel="https://custom.test"',
])
def test_reject_invalid(value):
    with pytest.raises(ValueError):
        parse_links([value])


def test_ambiguity_and_budgets():
    links = parse_links(['</a>; rel=next, </b>; rel=next'])
    with pytest.raises(ValueError, match="Ambiguous"):
        relation_target(links, "next")
    with pytest.raises(ValueError):
        parse_links(['</a>; rel=next, </b>; rel=prev'], max_links=1)
    with pytest.raises(ValueError):
        parse_links(['</a>; rel=next'], max_bytes=3)


def test_same_origin_selection():
    base = "https://example.test/items?page=1"
    assert same_origin_target(base, parse_links(['<?page=2>; rel=next']), "next") == "https://example.test/items?page=2"
    for target in ("https://other.test/a", "//other.test/a"):
        with pytest.raises(PermissionError):
            same_origin_target(base, parse_links([f'<{target}>; rel=next']), "next")


def test_reject_alternate_link_context():
    with pytest.raises(ValueError, match="Link context"):
        relation_target(parse_links(['</a>; rel=next; anchor="/other"']), "next")
