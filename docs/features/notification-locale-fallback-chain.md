# Add notification locale fallback chain

API: `pyweb.notification_locale_selection`.

- `locale_key(value)`
- `locale_catalog(available)`
- `locale_chain(value)`
- `match_locale(preferred,available)`
- `resolve_locale_preferences(preferences,available,*,default)`
- `locale_language_groups(available)`
- `locale_resolution_report(preferred,available,*,default)`
- `locale_missing(required,available)`
- `locale_changes(before,after)`
- `localized_payload(payloads,preferences,*,default)`

Usage examples in regression tests. CI not verified.
