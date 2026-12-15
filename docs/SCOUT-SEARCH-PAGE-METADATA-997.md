# Expose validated search pagination metadata without widening document projection

search_page returns projected hits, requested limit and offset, and the provider's validated nonnegative estimated total. search retains its existing list return type and does not require metadata.
