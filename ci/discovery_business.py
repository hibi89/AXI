"""Twelve public integer repairs with independent case partitions. Never import in solver."""
from itertools import product
from random import Random
from axi.task import digest
from discovery_questions import predict,Program,canonical

N = range(0,17)
P = range(1,15)
S = range(-10,11)


def definitions():
    return [
        ("parcels","Pay the fixed fee once and add a per-item charge.","fee count rate",
         "(fee+count)*rate",(N,N,P),lambda f,n,r:f+n*r),
        ("vat","Compute subtotal plus tax in whole units. Round the total down.","price pct",
         "price*pct//100",(range(1,101),range(51)),lambda p,t:(p*(100+t))//100),
        ("inventory","Subtract shipped and damaged units. Never report negative inventory.","stock gone broken",
         "stock-gone+broken",(N,N,N),lambda s,g,b:max(0,s-g-b)),
        ("overlap","Count days shared by two intervals [0,end] and [left,right], inclusive. Reversed means empty.","end left right",
         "max(0,max(end,right)-left)",(N,N,N),lambda e,l,r:max(0,min(e,r)-l+1)),
        ("wrap","Move forward by a signed offset on a zero-based ring of the specified size.","pos delta size",
         "pos+delta%size",(N,S,P),lambda p,d,n:(p+d)%n),
        ("balance","Return the absolute difference between inbound and outbound item counts.","received shipped",
         "received-shipped",(range(40),range(40)),lambda r,s:abs(s-r)),
        ("bill","Charge for each unit over the free allowance at the stated rate.","used free rate",
         "max(0,used-free*rate)",(N,N,P),lambda u,f,r:max(0,u-f)*r),
        ("ramp","Compute displacement after t steps, beginning at start, adding speed per step.","start t speed",
         "(start+t)*speed",(S,N,S),lambda a,t,v:a+v*t),
        ("teams","Compute maximum number of full teams, each needs one driver and two loaders.","drivers loaders",
         "max(drivers,loaders)//2",(range(35),range(35)),lambda d,l:min(d,l//2)),
        ("thermo","Return twice the distance from freezing (0) plus a calibration bias.","temp bias",
         "abs(temp*2+bias)",(S,S),lambda t,b:2*abs(t)+b),
        ("surcharge","If total reaches threshold waive fee, otherwise include it.","total threshold fee",
         "total+fee if total<=threshold else total",(N,N,P),lambda a,b,c:a if a>=b else a+c),
        ("deposit","For each complete bundle pay base and for each leftover unit pay one.","count size base",
         "count//size+base*count%size",(N,P,P),lambda c,s,b:divmod(c,s)[0]*b+divmod(c,s)[1])]


def fresh():
    for key,request,fields,src,limits,fn in definitions():
        names = fields.split()
        domain = [dict(zip(names,v)) for v in product(*limits)]
        Random(11701+sum(key.encode())).shuffle(domain)
        def answer(x,n=names,f=fn):
            return f(*(x[k] for k in n))
        broken = Program(src)
        idx = next(i for i,x in enumerate(domain) if predict(broken,x)!=canonical(answer(x)))
        domain.insert(0,domain.pop(idx))
        t = dict(source=src,request=request,inputs=names,examples=[[x,answer(x)] for x in domain[:4]])
        assert len(set(map(digest,domain)))==len(domain)>=100
        yield key,t,domain[4:36],answer,domain[36:]
