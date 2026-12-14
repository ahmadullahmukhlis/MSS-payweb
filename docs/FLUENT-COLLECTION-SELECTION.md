# Fluent collection selection and windows

`Collection.first_or_fail(predicate)` returns the first match or raises LookupError. `sole(predicate)` requires exactly one match and raises ValueError for multiple matches. Both distinguish a legitimate None item from a missing item. LazyCollection supports both lookup operations and stops at the first match or second matching item respectively; it is single-pass.

Eager collections also provide `sliding(size, step=1)` (complete windows only), `median(key=None)` (None for empty collections), and `zip(*sources, strict=False)` (shortest input by default; unequal lengths fail with strict=True). These operate through the existing fluent collection interface and do not mutate the original collection.
