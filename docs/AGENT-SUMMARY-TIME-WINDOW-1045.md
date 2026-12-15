# Expose time-window filtering in authenticated agent summaries

Agent summaries accept optional inclusive lower and exclusive upper epoch-second cutoffs, returning HTTP 422 for invalid windows and preserving authenticated owner scope.
