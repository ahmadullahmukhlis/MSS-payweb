"""Pennant-inspired feature management for the matching MSS PyWeb core."""
from pyweb.pennant import Feature, Features
from pyweb.persistent_feature_assignments import Assignments
from pyweb.feature_rollout import FeatureRollout
from pyweb.pennant_guard import FeatureContext, require_feature

__all__ = [
    "Feature", "Features", "Assignments", "FeatureRollout",
    "FeatureContext", "require_feature",
]
from pyweb.pennant_snapshot import snapshot_router
from pyweb.pennant_bulk import change_assignments
from pyweb.pennant_multi_guard import require_features
from pyweb.pennant_assignment_inventory import assignment_page
__all__ += ["snapshot_router","change_assignments","require_features","assignment_page"]
from pyweb.pennant_admin_api import admin_router
from pyweb.pennant_explain_api import explanation_router
from pyweb.pennant_explain import explain_feature
__all__ += ["admin_router","explanation_router","explain_feature"]
