"""Deterministic per-subject rollout with explicit assignment overrides."""
import hashlib
from .persistent_feature_assignments import FeatureAssignment, Assignments

class FeatureRollout:
    def __init__(self, db, *, namespace="default"):
        if not isinstance(namespace, str) or not 1 <= len(namespace) <= 128:
            raise ValueError("Invalid rollout namespace")
        if "\x00" in namespace:raise ValueError("Invalid rollout namespace")
        try:namespace.encode("utf-8")
        except UnicodeEncodeError:raise ValueError("Invalid rollout namespace") from None
        self.db, self.namespace = db, namespace

    def bucket(self, feature, subject):
        Assignments.validate(feature, subject)
        import json
        data = json.dumps([self.namespace, feature, subject], ensure_ascii=True, separators=(",", ":")).encode()
        return int.from_bytes(hashlib.sha256(data).digest()[:8], "big") % 10000

    def buckets(self,feature,subjects):
        """Inspect deterministic buckets for a bounded set of distinct subjects."""
        if not isinstance(subjects,(list,tuple)) or len(subjects)>500:
            raise ValueError("Invalid subject selection")
        Assignments.validate(feature,"validation")
        for subject in subjects:Assignments.validate(feature,subject)
        if len(set(subjects))!=len(subjects):raise ValueError("Duplicate subjects")
        return {subject:self.bucket(feature,subject) for subject in subjects}

    def enabled(self, feature, subject, *, basis_points, eligible=True):
        if type(basis_points) is not int or not 0 <= basis_points <= 10000:
            raise ValueError("Expected 0 to 10000 basis points")
        if type(eligible) is not bool:
            raise TypeError("Expected boolean eligibility")
        Assignments.validate(feature, subject)
        if not eligible:
            return False
        with self.db.transaction() as session:
            row = session.get(FeatureAssignment, (feature, subject))
            if row is not None:
                return row.enabled
        return self.bucket(feature, subject) < basis_points
