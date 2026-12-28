"""Reconcile invoice quantities and catalog values in minor units. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from collections import Counter


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"sku", "quantity", "price"}.issubset(row):
            return None
        sku, quantity, price = row["sku"], row["quantity"], row["price"]
        if type(sku) is not str or not 1 <= len(sku.strip()) <= 128:
            return None
        if type(quantity) is not int or abs(quantity) >= 2**63:
            return None
        if type(price) is not int or abs(price) >= 2**63:
            return None
        if not (quantity > 0 and price >= 0):
            return None
        result.append((sku, quantity, price))
    return result


def subtotal(expected):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(q * p for _, q, p in x) == expected

    return Rule(check, "Invalid subtotal.")


def catalog_price(catalog):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(catalog.get(k) == p for k, _, p in x)

    return Rule(check, "Invalid catalog price.")


def quantity_limits(stock):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        totals = Counter()
        for sku, q, _ in x:
            totals[sku] += q
        return all(n <= stock.get(k, 0) for k, n in totals.items())

    return Rule(check, "Invalid quantity limits.")


def uniform_prices():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        costs = dict((k, p) for k, _, p in x)
        return all(costs[k] == p for k, _, p in x)

    return Rule(check, "Invalid uniform prices.")


def line_cap(limit):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(q * p <= limit for _, q, p in x)

    return Rule(check, "Invalid line cap.")
