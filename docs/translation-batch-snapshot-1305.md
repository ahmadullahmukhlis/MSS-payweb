# Preserve a consistent translation snapshot during batch rendering

Hold the existing catalog lock across batch rendering to prevent concurrent catalog invalidation from mixing translations.
