# Reject scalar roles in single-ability authorization checks

RolePolicy.allows now applies the same role-iterable validation as allows_all and allows_any. Pass a list or tuple of roles.
