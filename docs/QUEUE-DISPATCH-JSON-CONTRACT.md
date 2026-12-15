# Enforce finite bounded queue payloads and validated dispatch delays

Standalone dispatch rejects non-finite or non-serializable JSON, payloads larger than 1 MiB and invalid integer delays before inserting jobs. Delay is bounded to one year. Existing delayed jobs and group dispatch APIs are unchanged; apply the documented limits to new submissions.
