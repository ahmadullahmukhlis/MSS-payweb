from datetime import date
import pytest
from pyweb import form_value_parsers as p

@pytest.mark.parametrize("parse,good,expected,bad",[
    (p.slug_value,"annual-report","annual-report","bad slug"),
    (p.currency_code,"AFN","AFN","afn"),
    (p.country_code,"AF","AF","AFG"),
    (p.telephone_e164,"+93700123456","+93700123456","0093700123456"),
    (p.month_value,"2026-12",date(2026,12,1),"2026-13"),
    (p.week_value,"2026-W01",date(2025,12,29),"2026-W54"),
    (p.color_value,"#AABBCC","#aabbcc","#abc"),
    (p.unsigned_hex(length=4),"Ab12","ab12","abc"),
])
def test_parser_contract(parse,good,expected,bad):
    assert parse(good)==expected
    with pytest.raises(ValueError):parse(bad)

def test_timezone():
    assert p.timezone_value("Asia/Kabul").key=="Asia/Kabul"
    with pytest.raises(ValueError):p.timezone_value("../UTC")

def test_network():
    parse=p.network_prefix(version=4)
    assert str(parse("192.0.2.0/24"))=="192.0.2.0/24"
    with pytest.raises(ValueError):parse("192.0.2.1/24")
    with pytest.raises(ValueError):parse("2001:db8::/32")
