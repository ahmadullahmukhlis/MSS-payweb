# Reject anonymous Nova resource mutations before invoking policies

CRUD now rejects a missing principal before resource policy, schema processing or mutation callbacks. Applications still must supply a trusted authentication dependency and explicit resource/row policies. No anonymous mutation is permitted, even with a permissive policy.
