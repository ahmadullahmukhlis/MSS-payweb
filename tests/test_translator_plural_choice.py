import json
from decimal import Decimal

import pytest

from pyweb.localization import Translator


def write_catalog(directory, locale, data):
    (directory / f'{locale}.json').write_text(json.dumps(data), encoding='utf-8')


def test_english_plural_and_locale_fallback(tmp_path):
    write_catalog(tmp_path, 'en', {
        'orders.one': ':count order for :name',
        'orders.other': ':count orders for :name',
        'plain': ':count results',
    })
    translator = Translator(tmp_path)
    assert translator.choice('orders', 1, locale='en-GB', name='A') == '1 order for A'
    assert translator.choice('orders', 0, name='A') == '0 orders for A'
    assert translator.choice('orders', 1.0, name='A') == '1.0 orders for A'
    assert translator.choice('orders', 3, locale='fr', name='B') == '3 orders for B'
    assert translator.choice('plain', 2) == '2 results'


def test_custom_plural_rule_and_catalog_other_fallback(tmp_path):
    write_catalog(tmp_path, 'xx', {'items.two': 'two', 'items.other': ':count items'})
    translator = Translator(tmp_path)
    def rule(number, locale):
        assert isinstance(number, Decimal)
        assert locale == 'xx'
        return 'two' if number == 2 else 'few'
    assert translator.choice('items', 2, locale='xx-ZZ', rule=rule) == 'two'
    assert translator.choice('items', 3, locale='xx', rule=rule) == '3 items'
    with pytest.raises(ValueError, match='non-English'):
        translator.choice('items', 2, locale='xx')
    with pytest.raises(ValueError, match='category'):
        translator.choice('items', 2, locale='xx', rule=lambda *_: 'bad')


def test_invalid_numbers_and_incomplete_catalog(tmp_path):
    write_catalog(tmp_path, 'en', {'items.one': 'one'})
    translator = Translator(tmp_path)
    for value in [float('inf'), float('nan'), Decimal('NaN')]:
        with pytest.raises(ValueError, match='finite'):
            translator.choice('items', value)
    with pytest.raises(TypeError):
        translator.choice('items', True)
    with pytest.raises(ValueError, match='other'):
        translator.choice('items', 4)
