def _line(net,bps):
    if type(net) is not int or not 0<=net<2**63 or type(bps) is not int or not 0<=bps<=10000:
        raise ValueError("Invalid tax line")
    return net,bps

def line_tax(net,bps):
    net,bps=_line(net,bps)
    return (net*bps+5000)//10000

def line_gross(net,bps):
    return net+line_tax(net,bps)

def invoice_net(lines):
    return sum(_line(n,r)[0] for n,r in lines)

def invoice_tax(lines):
    return sum(line_tax(n,r) for n,r in lines)

def invoice_totals(lines):
    lines=tuple(lines)
    net,tax=invoice_net(lines),invoice_tax(lines)
    return {"net":net,"tax":tax,"gross":net+tax}
