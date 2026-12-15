# Implement lazy flat mapping and lazy field extraction

LazyCollection.pluck and flat_map compose with take without materializing the upstream iterable. Both retain the single-pass lazy behavior.
