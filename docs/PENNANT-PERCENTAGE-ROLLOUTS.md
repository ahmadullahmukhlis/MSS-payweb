# Add deterministic feature rollout targeting to Pennant-style assignments

FeatureRollout uses existing persistent FeatureAssignment records as explicit overrides, with deterministic percentage rollout in basis points for unassigned eligible subjects. Increasing rollout retains previously selected subjects if the namespace remains stable. Eligibility always takes priority. Feature flags are not authorization controls. No new migration beyond the existing feature assignment schema is required.
