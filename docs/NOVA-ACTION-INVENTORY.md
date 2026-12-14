# Add record-scoped administrative action availability inventory

Use available_actions to render permitted administrative action controls for an authenticated record viewer. It checks view access, resource action policy and record policy without executing callbacks. Availability is advisory; the existing execute method must reauthorize on every mutation.
