# Add bounded queue failure and retry alert evaluation

inspect_queue evaluates failed and retried attempt ratios plus mean runtime over the framework's durable queue history, with a sample floor and configurable thresholds. It returns structured alerts suitable for an authorized dashboard or a scheduler callback. Attempt ratios are not unique-job failure rates; no external notifications or scheduler are installed automatically.
