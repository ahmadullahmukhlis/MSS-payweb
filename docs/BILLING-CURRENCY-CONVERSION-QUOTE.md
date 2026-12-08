# Exact fixed-rate billing conversion quotes

Convert integer minor units with a supplied trusted decimal exchange rate and explicitly configured currency precision. Uses half-even rounding. Does not fetch live rates, execute FX trades or determine regulatory rounding requirements.

Run `pytest tests/test_billing_currency_conversion_quote.py`.
