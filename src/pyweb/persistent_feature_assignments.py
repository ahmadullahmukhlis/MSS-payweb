from sqlalchemy import String,Boolean,delete,select
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model

class FeatureAssignment(Model):
    __tablename__="pyweb_feature_assignments"
    feature:Mapped[str]=mapped_column(String(100),primary_key=True)
    subject:Mapped[str]=mapped_column(String(160),primary_key=True)
    enabled:Mapped[bool]=mapped_column(Boolean,nullable=False)

class Assignments:
    def __init__(self,db):self.db=db
    @staticmethod
    def validate(feature,subject):
        if not isinstance(feature,str) or not 1<=len(feature)<=100 or not isinstance(subject,str) or not 1<=len(subject)<=160:raise ValueError("Invalid assignment identity")
        for value in (feature,subject):
            if "\x00" in value:raise ValueError("Invalid assignment identity")
            try:value.encode("utf-8")
            except UnicodeEncodeError:raise ValueError("Invalid assignment identity") from None
    def set(self,feature,subject,enabled):
        self.validate(feature,subject)
        if type(enabled) is not bool:raise ValueError("Expected boolean")
        with self.db.transaction() as s:
            s.merge(FeatureAssignment(feature=feature,subject=subject,enabled=enabled))
    def set_many(self,subject,assignments):
        """Validate the entire feature assignment batch before persistence."""
        if not isinstance(assignments,dict) or not 1<=len(assignments)<=100:
            raise ValueError("Invalid assignment batch")
        for feature,enabled in assignments.items():
            self.validate(feature,subject)
            if type(enabled) is not bool:raise ValueError("Expected boolean")
        with self.db.transaction() as s:
            for feature,enabled in assignments.items():
                s.merge(FeatureAssignment(feature=feature,subject=subject,enabled=enabled))
        return len(assignments)

    def enabled(self,feature,subject,*,default=False):
        self.validate(feature,subject)
        if type(default) is not bool:raise ValueError("Expected boolean default")
        with self.db.transaction() as s:
            row=s.get(FeatureAssignment,(feature,subject))
            return default if row is None else row.enabled
    def page(self,subject,*,after=None,limit=100,enabled=None):
        if enabled is not None and type(enabled) is not bool:raise ValueError('Invalid assignment state')
        self.validate("validation",subject)
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page size")
        stmt=select(FeatureAssignment.feature,FeatureAssignment.enabled).where(FeatureAssignment.subject==subject)
        if enabled is not None:stmt=stmt.where(FeatureAssignment.enabled==enabled)
        if after is not None:
            self.validate(after,subject)
            stmt=stmt.where(FeatureAssignment.feature>after)
        with self.db.transaction() as s:
            rows=s.execute(stmt.order_by(FeatureAssignment.feature).limit(limit+1)).all()
        data=[{"feature":name,"enabled":enabled} for name,enabled in rows[:limit]]
        return {"data":data,"next_after":data[-1]["feature"] if len(rows)>limit else None}

    def get_many(self,subject,features):
        """Return only stored overrides for a bounded subject selection."""
        if not isinstance(features,(list,tuple)) or len(features)>100:
            raise ValueError("Invalid feature selection")
        self.validate("validation",subject)
        for feature in features:self.validate(feature,subject)
        if len(set(features))!=len(features):raise ValueError("Duplicate features")
        if not features:return {}
        with self.db.transaction() as s:
            rows=dict(s.execute(select(FeatureAssignment.feature,FeatureAssignment.enabled).where(
                FeatureAssignment.subject==subject,FeatureAssignment.feature.in_(features))).all())
        return {feature:rows[feature] for feature in features if feature in rows}

    def remove_many(self,subject,features):
        """Remove explicit overrides for one subject without modifying others."""
        if not isinstance(features,(list,tuple)) or not 1<=len(features)<=100:
            raise ValueError("Invalid feature selection")
        for feature in features:self.validate(feature,subject)
        if len(set(features))!=len(features):raise ValueError("Duplicate features")
        with self.db.transaction() as s:
            return s.execute(delete(FeatureAssignment).where(FeatureAssignment.subject==subject,
                FeatureAssignment.feature.in_(features))).rowcount

    def remove(self,feature,subject):
        self.validate(feature,subject)
        with self.db.transaction() as s:
            return bool(s.execute(delete(FeatureAssignment).where(FeatureAssignment.feature==feature,FeatureAssignment.subject==subject)).rowcount)
