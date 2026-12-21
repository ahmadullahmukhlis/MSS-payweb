# Add validation unicode input normalization

Module: `pyweb.validation_unicode_text`.

- `unicode_digit_ascii(value)`
- `unicode_casefold(value,*,maximum=4096)`
- `unicode_compare(left,right,*,maximum=4096)`
- `unicode_space_normalize(value,*,maximum=4096)`
- `unicode_control_positions(value)`
- `unicode_category_counts(value)`
- `unicode_safe_identifier(value,*,maximum=128)`
- `unicode_text_report(value)`
- `unicode_unique_texts(values,*,maximum=1000)`
- `unicode_input_rule(*,maximum=4096,allow_format=False)`

Regression tests provide usage examples. CI execution pending.
