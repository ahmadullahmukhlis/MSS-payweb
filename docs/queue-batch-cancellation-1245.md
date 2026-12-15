# Implement atomic cancellation of selected pending standalone jobs

Cancel up to 500 distinct pending standalone jobs in a single conditional UPDATE. Running jobs and group members are excluded; return the affected row count.
