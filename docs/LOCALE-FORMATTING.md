# locale-formatting

Opt-in APIs in `pyweb.locale_formatting`.

Explicit formatting conventions, not full CLDR or ICU support. Gregorian dates only; plural selection is a simple one/other convention, not full linguistic localization. Does not automatically replace the existing Translator.

- `select_locale`: `select_locale('ps-AF',['en','ps'],'en')=='ps'`
- `locale_chain`: `locale_chain('ps-AF','en')==('ps-AF','ps','en')`
- `catalog_lookup`: `catalog_lookup({'en':{'x':'Hi'}},'ps','x')=='Hi'`
- `interpolate`: `interpolate('Hi :name',{'name':'Ali'})=='Hi Ali'`
- `plural_category`: `plural_category(2,'en')=='other'`
- `plural_message`: `plural_message({'one':':count item','other':':count items'},2,'en')=='2 items'`
- `direction`: `direction('ps-AF')=='rtl'`
- `local_digits`: `local_digits(12,'arabext')=='۱۲'`
- `format_decimal`: `format_decimal('1234.5',2,separator=',',group='.')=='1.234,50'`
- `format_calendar`: `format_calendar(date(2025,1,2),'dmy','/')=='02/01/2025'`
- `format_clock`: `format_clock(datetime(2025,1,1,13,5))=='13:05'`
- `merge_catalogs`: `merge_catalogs({'en':{'a':'x'}},{'en':{'b':'y'}})=={'en':{'a':'x','b':'y'}}`

Run `python -m pytest -q tests/test_locale_formatting.py`.
