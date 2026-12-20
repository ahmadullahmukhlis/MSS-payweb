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

    def with_namespace(self,namespace):
        return FeatureRollout(self.db,namespace=namespace)

    def bucket_percent(self,feature,subject):
        return self.bucket(feature,subject)/100

    def cohort(self,feature,subjects,basis_points):
        if type(basis_points) is not int or not 0<=basis_points<=10000:raise ValueError("Invalid rollout rate")
        return tuple(s for s,b in self.buckets(feature,subjects).items() if b<basis_points)

    def excluded_cohort(self,feature,subjects,basis_points):
        selected=set(self.cohort(feature,subjects,basis_points))
        return tuple(s for s in subjects if s not in selected)

    def assignment_override(self,feature,subject):
        Assignments.validate(feature,subject)
        with self.db.transaction() as session:
            row=session.get(FeatureAssignment,(feature,subject))
            return None if row is None else row.enabled

    def decision(self,feature,subject,*,basis_points,eligible=True):
        if type(basis_points) is not int or not 0<=basis_points<=10000 or type(eligible) is not bool:raise ValueError("Invalid rollout policy")
        bucket=self.bucket(feature,subject)
        if not eligible:return {"enabled":False,"reason":"ineligible","bucket":bucket}
        override=self.assignment_override(feature,subject)
        return {"enabled":bucket<basis_points if override is None else override,"reason":"bucket" if override is None else "override","bucket":bucket}

    def evaluate_many(self,feature,subjects,*,basis_points,eligible=True):
        self.buckets(feature,subjects)
        return {s:self.decision(feature,s,basis_points=basis_points,eligible=eligible) for s in subjects}

    def cohort_change(self,feature,subjects,old,new):
        previous=set(self.cohort(feature,subjects,old))
        current=set(self.cohort(feature,subjects,new))
        return {"added":tuple(s for s in subjects if s in current-previous),"removed":tuple(s for s in subjects if s in previous-current)}

    def cohort_summary(self,feature,subjects,basis_points):
        count=len(self.cohort(feature,subjects,basis_points))
        return {"total":len(subjects),"included":count,"excluded":len(subjects)-count}

    def bucket_histogram(self,feature,subjects,groups=10):
        if type(groups) is not int or not 1<=groups<=100:raise ValueError("Invalid group count")
        counts=[0]*groups
        for bucket in self.buckets(feature,subjects).values():counts[bucket*groups//10000]+=1
        return tuple(counts)
