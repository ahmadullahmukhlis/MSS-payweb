# Reactive action policies

Components accepts an optional authorize_action(user, component_name, action_name) callback in addition to the existing component-level policy. The default preserves the old policy-only behavior. Provide both for sensitive actions. Register only trusted templates, Pydantic schemas and handlers at startup.

Action data is validated by the declared schema. Use strict schemas with extra='forbid' when appropriate. The component handler is never called after a failed policy or validation check. Validation errors from the action schema do not echo rejected inputs or custom validator messages. Component responses and handled errors use Cache-Control: no-store. FastAPI's outer request-body validation and authentication dependency errors retain their existing behavior. Set proxy request-size limits: max_data_bytes bounds the encoded parsed action data, not the raw HTTP body. Authorization is not input validation; object-level authorization and transaction management remain the application's responsibility.

This is a server-rendered action component API, not full Livewire parity. Persistent component state, model binding, file uploads, automatic DOM diffing and browser event wiring remain distinct work.
