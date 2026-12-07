# Collections and helpers

Use collect(iterable) for an eager sequence, or LazyCollection(iterable) for a one-pass stream. Methods return new wrappers; they do not mutate the input sequence or deep-copy contained objects. Dictionary grouping uses Python hashable keys; duplicate keys in key_by use the last item. Numeric aggregate operations use Python numeric types (including Decimal). No PHP loose equality, implicit coercion, higher-order messages, or wildcard dot-path evaluation is implemented. Map and filter take a Python callable, and pluck, grouping and sorting accept a callable or mapping dot path. Lazy sources are consumed once: create a fresh source for another pass. Use take before materializing an infinite stream.

Str exposes case conversion, Unicode slugging, whitespace normalization, substring helpers and cryptographically secure random alphanumeric strings. String length counts Python code points, not grapheme clusters. Slugs retain Unicode letters, which is useful for international content. This is a subset of Laravel's collections and string surface, not an API-compatible PHP port.

Examples:

    from pyweb.collections import collect
    from pyweb.strings import Str
    names = collect([{'name':'Ada'},{'name':'Linus'}]).pluck('name').all()
    slug = Str.slug('Hello World')

Reference catalog: https://laravel.com/docs/collections and https://laravel.com/docs/strings
