# http-negotiation

Opt-in APIs in `pyweb.http_negotiation`.

Simplified negotiation for token lists; media parameters beyond q and quoted separators are not supported. Not a full RFC parser.

- `parse_preferences`: `parse_preferences('text/html;q=0.5')[0][1]==Decimal('0.5')`
- `media_specificity`: `media_specificity('text/*','text/html')==1`
- `language_specificity`: `language_specificity('en','en-us')==2`
- `token_specificity`: `token_specificity('*','gzip')==0`
- `media_quality`: `media_quality('text/*,text/html;q=0','text/html')==0`
- `language_quality`: `language_quality('en;q=0.5','en-us')==Decimal('0.5')`
- `encoding_quality`: `encoding_quality('gzip','identity')==1`
- `negotiate_media`: `negotiate_media('application/json',['text/html','application/json'])=='application/json'`
- `negotiate_language`: `negotiate_language('fr,en;q=0.5',['en','fr'])=='fr'`
- `negotiate_encoding`: `negotiate_encoding('gzip,identity;q=0',['identity','gzip'])=='gzip'`
- `accepts_media`: `accepts_media('*/*','text/plain')`
- `accepts_language`: `not accepts_language('en','fr')`

Run `python -m pytest -q tests/test_http_negotiation.py`.
