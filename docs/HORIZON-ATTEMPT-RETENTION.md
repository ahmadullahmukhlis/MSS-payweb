# Add bounded queue attempt history retention batches

Run prune_attempts from a trusted maintenance job. Each call deletes at most limit historical telemetry rows, preserving cutoff and recent attempts and never touching queued job payloads. Repeat on subsequent maintenance invocations if more is true.
