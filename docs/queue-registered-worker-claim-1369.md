# Restrict worker claims to locally registered job handlers

Keep jobs registered on other workers untouched, including exhausted-lease updates. An empty worker still reconciles groups but does not claim jobs.
