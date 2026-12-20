from datetime import datetime,timezone
def cache_age(date: datetime, now: datetime, age: int=0):
    if date.utcoffset() is None or now.utcoffset() is None:
        raise ValueError("Timezone required")
    if type(age) is not int or age<0:
        raise ValueError("Invalid age")
    return max(age,0,int((now.astimezone(timezone.utc)-date.astimezone(timezone.utc)).total_seconds()))
