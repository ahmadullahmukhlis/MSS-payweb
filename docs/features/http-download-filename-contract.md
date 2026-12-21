# Add http download filename contract

API: `pyweb.http_content_disposition`.

- `inline_header(filename)`
- `download_filename(filename)`
- `filename_with_extension(name,extension)`
- `filename_fallback(filename)`
- `filename_utf8_parameter(filename)`
- `disposition_headers(filename,*,inline=False)`
- `apply_disposition(response,filename,*,inline=False)`
- `filename_from_mime(stem,media_type)`
- `filename_byte_budget(filename,*,maximum=255)`
- `download_response(data,filename,*,media_type='application/octet-stream',maximum=10485760)`

Usage examples in regression tests. CI not verified.
