# money-minor

Opt-in helpers in `pyweb.money_minor`.

- `to_minor`: `to_minor('1.235')==124`
- `from_minor`: `from_minor(123)==Decimal('1.23')`
- `add_minor`: `add_minor(1,2,3)==6`
- `subtract_minor`: `subtract_minor(5,2)==3`
- `multiply_minor`: `multiply_minor(100,'1.2')==120`
- `percentage_minor`: `percentage_minor(1000,15)==150`
- `split_minor`: `split_minor(-10,3)==[-4,-3,-3]`
- `allocate_minor`: `allocate_minor(10,[1,2])==[3,7]`
- `discount_minor`: `discount_minor(100,10)==90`
- `tax_minor`: `tax_minor(100,10)==10`
- `inclusive_tax_minor`: `inclusive_tax_minor(110,10)==10`
- `format_minor`: `format_minor(123,'usd')=='USD 1.23'`

Run `python -m pytest -q tests/test_money_minor.py`. Tests not executed. Money helpers do not infer currency scales or local tax law; calendar business days use caller-provided holidays.
