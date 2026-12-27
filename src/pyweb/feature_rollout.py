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
        if type(eligible) is not bool:raise ValueError('Invalid rollout eligibility')
        self.buckets(feature,subjects)
        subjects=tuple(self.buckets(feature,subjects))
        return self.decisions_for(feature,dict.fromkeys(subjects,eligible),basis_points=basis_points)

    def cohort_change(self,feature,subjects,old,new):
        if any(type(rate) is not int or not 0<=rate<=10000 for rate in (old,new)):raise ValueError('Invalid rollout rate')
        buckets=self.buckets(feature,subjects)
        previous={s for s,b in buckets.items() if b<old}
        current={s for s,b in buckets.items() if b<new}
        return {"added":tuple(s for s in subjects if s in current-previous),"removed":tuple(s for s in subjects if s in previous-current)}

    def cohort_summary(self,feature,subjects,basis_points):
        count=len(self.cohort(feature,subjects,basis_points))
        return {"total":len(subjects),"included":count,"excluded":len(subjects)-count}

    def bucket_histogram(self,feature,subjects,groups=10):
        if type(groups) is not int or not 1<=groups<=100:raise ValueError("Invalid group count")
        counts=[0]*groups
        for bucket in self.buckets(feature,subjects).values():counts[bucket*groups//10000]+=1
        return tuple(counts)


    def decisions_for(self,feature,eligibility,*,basis_points):
        from sqlalchemy import select
        if not isinstance(eligibility,dict) or len(eligibility)>500 or any(type(v) is not bool for v in eligibility.values()):
            raise ValueError("Invalid eligibility map")
        if type(basis_points) is not int or not 0<=basis_points<=10000:
            raise ValueError("Invalid rollout rate")
        buckets=self.buckets(feature,list(eligibility))
        if not any(eligibility.values()):
            return {s:{'enabled':False,'reason':'ineligible','bucket':b} for s,b in buckets.items()}
        with self.db.transaction() as session:
            overrides=dict(session.execute(select(FeatureAssignment.subject,FeatureAssignment.enabled).where(
                FeatureAssignment.feature==feature,FeatureAssignment.subject.in_([s for s,allowed in eligibility.items() if allowed]))).all())
        return {s:{"enabled":False if not eligibility[s] else overrides.get(s,b<basis_points),
                   "reason":"ineligible" if not eligibility[s] else "override" if s in overrides else "bucket",
                   "bucket":b} for s,b in buckets.items()}

    def enabled_subjects(self,feature,eligibility,*,basis_points):
        return tuple(s for s,row in self.decisions_for(feature,eligibility,basis_points=basis_points).items() if row["enabled"])

    def disabled_subjects(self,feature,eligibility,*,basis_points):
        return tuple(s for s,row in self.decisions_for(feature,eligibility,basis_points=basis_points).items() if not row["enabled"])

    def decision_summary(self,feature,eligibility,*,basis_points):
        rows=self.decisions_for(feature,eligibility,basis_points=basis_points)
        return {"total":len(rows),"enabled":sum(r["enabled"] for r in rows.values()),
                "ineligible":sum(r["reason"]=="ineligible" for r in rows.values()),
                "overrides":sum(r["reason"]=="override" for r in rows.values())}

    def bucket_range(self,feature,subjects,*,lower,upper):
        if type(lower) is not int or type(upper) is not int or not 0<=lower<=upper<=10000:
            raise ValueError("Invalid bucket interval")
        return tuple(s for s,b in self.buckets(feature,subjects).items() if lower<=b<upper)

    def ordered_cohort(self,feature,subjects):
        return tuple(sorted(self.buckets(feature,subjects).items(),key=lambda row:(row[1],row[0])))

    def minimum_rate_for(self,feature,subjects):
        return max(self.buckets(feature,subjects).values(),default=-1)+1

    def cohort_at_rates(self,feature,subjects,rates):
        if not isinstance(rates,(tuple,list)) or len(rates)>100 or any(type(r) is not int or not 0<=r<=10000 for r in rates) or len(set(rates))!=len(rates):
            raise ValueError("Invalid rates")
        buckets=self.buckets(feature,subjects)
        return {r:tuple(s for s,b in buckets.items() if b<r) for r in rates}

    def compare_namespaces(self,feature,subjects,namespace):
        a=self.buckets(feature,subjects)
        b=self.with_namespace(namespace).buckets(feature,subjects)
        return {s:(a[s],b[s]) for s in a}

    def rate_for_subject(self,feature,subject):
        return self.bucket(feature,subject)+1
