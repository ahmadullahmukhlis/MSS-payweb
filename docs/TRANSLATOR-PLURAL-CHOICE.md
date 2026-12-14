# Plural translation catalogs

The existing JSON catalog accepts flat keys such as `orders.one` and `orders.other`.

```json
{"orders.one": ":count order", "orders.other": ":count orders"}
```

Call `translator.choice('orders', 3, locale='en-GB')`. It uses the same locale fallback chain and parameter interpolation as normal translation. The count is inserted as `:count`; callers may provide additional parameters. The built-in English rule distinguishes integer one from counts with visible fraction digits. For other languages, pass a locale-aware rule implementing the required CLDR categories; unsupported non-English catalogs fail explicitly rather than guessing. The callback receives a Decimal count and the normalized catalog locale, and may return zero, one, two, few, many, or other. A missing selected form falls back to that catalog's other form. This is not a comprehensive multilingual CLDR implementation.
