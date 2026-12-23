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

    def defined(self,feature,subject):
        return feature in self.get_many(subject,[feature])

    def subject_count(self,feature,*,enabled=None):
        from sqlalchemy import func
        self.validate(feature,'validation')
        if enabled is not None and type(enabled) is not bool: raise ValueError('Invalid state')
        stmt=select(func.count()).select_from(FeatureAssignment).where(FeatureAssignment.feature==feature)
        if enabled is not None: stmt=stmt.where(FeatureAssignment.enabled==enabled)
        with self.db.transaction() as s: return s.scalar(stmt)

    def feature_count(self,subject):
        from sqlalchemy import func
        self.validate('validation',subject)
        with self.db.transaction() as s: return s.scalar(select(func.count()).select_from(FeatureAssignment).where(FeatureAssignment.subject==subject))

    def subjects(self,feature,*,after=None,limit=100):
        self.validate(feature,after if after is not None else 'validation')
        if type(limit) is not int or not 1<=limit<=100: raise ValueError('Invalid page')
        stmt=select(FeatureAssignment.subject).where(FeatureAssignment.feature==feature)
        if after is not None: stmt=stmt.where(FeatureAssignment.subject>after)
        with self.db.transaction() as s: return tuple(s.scalars(stmt.order_by(FeatureAssignment.subject).limit(limit)))

    def clear_subject(self,subject):
        self.validate('validation',subject)
        with self.db.transaction() as s: return s.execute(delete(FeatureAssignment).where(FeatureAssignment.subject==subject)).rowcount

    def clear_feature(self,feature):
        self.validate(feature,'validation')
        with self.db.transaction() as s: return s.execute(delete(FeatureAssignment).where(FeatureAssignment.feature==feature)).rowcount

    def compare_and_set(self,feature,subject,expected,enabled):
        from sqlalchemy import update
        self.validate(feature,subject)
        if type(expected) is not bool or type(enabled) is not bool: raise ValueError('Expected boolean')
        with self.db.transaction() as s: return s.execute(update(FeatureAssignment).where(FeatureAssignment.feature==feature,FeatureAssignment.subject==subject,FeatureAssignment.enabled==expected).values(enabled=enabled)).rowcount==1

    def enabled_features(self,subject,*,limit=100):
        return tuple(row['feature'] for row in self.page(subject,enabled=True,limit=limit)['data'])

    def disabled_features(self,subject,*,limit=100):
        return tuple(row['feature'] for row in self.page(subject,enabled=False,limit=limit)['data'])

    def missing(self,subject,features):
        present=self.get_many(subject,features)
        return tuple(name for name in features if name not in present)

    def set_subjects(self,feature,values):
        if not isinstance(values,dict) or not 1<=len(values)<=100: raise ValueError("Invalid subject batch")
        for subject,state in values.items():
            self.validate(feature,subject)
            if type(state) is not bool: raise ValueError("Expected boolean")
        with self.db.transaction() as s:
            for subject,state in sorted(values.items()): s.merge(FeatureAssignment(feature=feature,subject=subject,enabled=state))
        return len(values)

    def subject_overrides(self,feature,subjects):
        if not isinstance(subjects,(tuple,list)) or len(subjects)>100: raise ValueError("Invalid subject selection")
        self.validate(feature,"validation")
        for subject in subjects: self.validate(feature,subject)
        if len(set(subjects))!=len(subjects): raise ValueError("Duplicate subjects")
        with self.db.transaction() as s:
            rows=dict(s.execute(select(FeatureAssignment.subject,FeatureAssignment.enabled).where(FeatureAssignment.feature==feature,FeatureAssignment.subject.in_(subjects))).all())
        return {subject:rows[subject] for subject in subjects if subject in rows}

    def remove_subjects(self,feature,subjects):
        if not isinstance(subjects,(tuple,list)) or len(subjects)>100: raise ValueError("Invalid subject selection")
        self.validate(feature,"validation")
        for subject in subjects: self.validate(feature,subject)
        if len(set(subjects))!=len(subjects): raise ValueError("Duplicate subjects")
        with self.db.transaction() as s:
            return s.execute(delete(FeatureAssignment).where(FeatureAssignment.feature==feature,FeatureAssignment.subject.in_(subjects))).rowcount

    def subject_states(self,feature,subjects,*,default=False):
        if type(default) is not bool: raise ValueError("Expected boolean default")
        rows=self.subject_overrides(feature,subjects)
        return {s:rows.get(s,default) for s in subjects}

    def missing_subjects(self,feature,subjects):
        rows=self.subject_overrides(feature,subjects)
        return tuple(s for s in subjects if s not in rows)

    def feature_summary(self,feature):
        from sqlalchemy import func
        self.validate(feature,"validation")
        with self.db.transaction() as s:
            counts=dict(s.execute(select(FeatureAssignment.enabled,func.count()).where(FeatureAssignment.feature==feature).group_by(FeatureAssignment.enabled)).all())
        return {"enabled":counts.get(True,0),"disabled":counts.get(False,0),"total":sum(counts.values())}

    def subject_summary(self,subject):
        from sqlalchemy import func
        self.validate("validation",subject)
        with self.db.transaction() as s:
            counts=dict(s.execute(select(FeatureAssignment.enabled,func.count()).where(FeatureAssignment.subject==subject).group_by(FeatureAssignment.enabled)).all())
        return {"enabled":counts.get(True,0),"disabled":counts.get(False,0),"total":sum(counts.values())}

    def feature_page(self,feature,*,after=None,limit=100,enabled=None):
        self.validate(feature,"validation")
        if type(limit) is not int or not 1<=limit<=100 or enabled is not None and type(enabled) is not bool: raise ValueError("Invalid page")
        stmt=select(FeatureAssignment.subject,FeatureAssignment.enabled).where(FeatureAssignment.feature==feature)
        if after is not None:
            self.validate(feature,after); stmt=stmt.where(FeatureAssignment.subject>after)
        if enabled is not None: stmt=stmt.where(FeatureAssignment.enabled==enabled)
        with self.db.transaction() as s: rows=s.execute(stmt.order_by(FeatureAssignment.subject).limit(limit+1)).all()
        return {"data":[{"subject":k,"enabled":v} for k,v in rows[:limit]],"next_after":rows[limit-1][0] if len(rows)>limit else None}

    def compare_and_remove(self,feature,subject,expected):
        self.validate(feature,subject)
        if type(expected) is not bool: raise ValueError("Expected boolean")
        with self.db.transaction() as s:
            return s.execute(delete(FeatureAssignment).where(FeatureAssignment.feature==feature,FeatureAssignment.subject==subject,FeatureAssignment.enabled==expected)).rowcount==1

    def clear_disabled(self,feature):
        self.validate(feature,"validation")
        with self.db.transaction() as s:
            return s.execute(delete(FeatureAssignment).where(FeatureAssignment.feature==feature,FeatureAssignment.enabled.is_(False))).rowcount
