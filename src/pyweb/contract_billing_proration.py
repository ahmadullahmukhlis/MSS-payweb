def _validate(amount,used,total):
    if any(type(x) is not int for x in (amount,used,total)) or not 0<=amount<2**63 or not 0<=used<=total or total<=0:
        raise ValueError("Invalid period or amount")
def earned_amount(amount,used,total):
    _validate(amount,used,total)
    return (amount*used+total//2)//total
def unused_amount(amount,used,total):
    return amount-earned_amount(amount,used,total)
def upgrade_charge(old,new,used,total):
    return unused_amount(new,used,total)-unused_amount(old,used,total)
def period_fraction(used,total):
    _validate(0,used,total)
    return used/total
def proration_summary(amount,used,total):
    earned=earned_amount(amount,used,total)
    return {"earned":earned,"unused":amount-earned}
