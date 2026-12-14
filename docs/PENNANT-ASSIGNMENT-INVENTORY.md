# Add policy-gated paginated feature override inventory

Call assignment_page with an authenticated management principal and a policy that authorizes viewing every subject override for the selected feature. Only persisted overrides are returned, including false; rollout defaults are not rows. Do not expose subject inventories to ordinary users. Each page rechecks authorization.
