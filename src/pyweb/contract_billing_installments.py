def installment_amounts(total,count):
    """Split integer minor units into installments, earliest remainder first."""
    if type(total) is not int or not 0<=total<2**63 or type(count) is not int or not 1<=count<=10000:
        raise ValueError("Invalid schedule")
    q,r=divmod(total,count)
    return tuple(q+(i<r) for i in range(count))

def installment_due(total,count,index):
    amounts=installment_amounts(total,count)
    if type(index) is not int or not 0<=index<count:
        raise ValueError("Invalid index")
    return amounts[index]

def cumulative_due(total,count,completed):
    amounts=installment_amounts(total,count)
    if type(completed) is not int or not 0<=completed<=count:
        raise ValueError("Invalid completed count")
    return sum(amounts[:completed])

def remaining_principal(total,count,completed):
    return total-cumulative_due(total,count,completed)

def installment_schedule(total,count):
    return tuple(enumerate(installment_amounts(total,count),1))
