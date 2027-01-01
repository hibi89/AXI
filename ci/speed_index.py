"""Research only: bounded, one-step lookahead for the AXI Python symbol index."""
import ast
import hashlib
import math
from collections import Counter, OrderedDict
from time import perf_counter_ns as clock
from mission_scope import read

LAGS = range(5, 25)
WINDOW = 64
TW = [(math.cos(-2*math.pi*j/WINDOW),math.sin(-2*math.pi*j/WINDOW)) for j in range(WINDOW)]

def simple(x):
    return next((p for p in LAGS if x[-p:]==x[-2*p:-p]),0)


def correlation(x):
    chance = sum(v*v for v in Counter(x).values())/len(x)**2
    if chance==1:
        return 0
    def score(p):
        ratio = sum(a==b for a,b in zip(x,x[p:]))/(len(x)-p)
        return (ratio-chance)/(1-chance)
    p = max(LAGS,key=score)
    return p if score(p)>=.72 else 0


def fft(a):
    if len(a)==1:
        return a
    left,right = fft(a[::2]),fft(a[1::2])
    products = [v*complex(*TW[i*WINDOW//len(a)]) for i,v in enumerate(right)]
    return [u+v for u,v in zip(left,products)]+[u-v for u,v in zip(left,products)]


def spectral(x):
    power = [0.]*(WINDOW//2+1)
    for key,count in Counter(x).items():
        y = fft([(v==key)-count/WINDOW for v in x])
        for j in range(1,len(power)):
            power[j]+=abs(y[j])**2*(1 if j==WINDOW//2 else 2)
    total = sum(power)
    if not total:
        return 0
    def score(p):
        return sum(power[int(k*WINDOW/p+.5)] for k in range(1,p//2+1))/total-(p-1)/(WINDOW-1)
    p = max(LAGS,key=score)
    return p if score(p)>.24 else 0


class Selector:
    def __init__(self,mode):
        if mode not in ("base","D","H","J","I","M"):
            raise ValueError("mode")
        self.mode=mode
        self.x=[]
        self.p=0
        self.age=self.ok=self.tried=self.cool=0
        self.calls=Counter()
        self.analysis=0
        self.miss_ns=0
        self.misses=0
        self.estimate={"H":0,"J":0,"I":0}
        self.pending=0
        self.failures=0

    def step(self,key):
        if self.pending:
            self.tried+=1
            self.ok+=int(self.x[-self.pending]==key)
            if self.tried==16:
                if self.ok>=13:
                    self.p=self.pending
                    self.calls["admit"]+=1
                    self.failures=0
                else:
                    self.calls["reject"]+=1
                    self.failures+=1
                    self.cool=min(64,16*self.failures) if self.mode=="M" else 0
                self.pending=0
                self.age=self.ok=self.tried=0
        elif self.p:
            self.age+=1
            self.ok+=int(self.x[-self.p]==key)
            if self.age==8:
                if self.ok<6:
                    self.p=0
                    self.calls["drop"]+=1
                self.age=self.ok=0
        self.x.append(key)
        if len(self.x)>WINDOW:
            self.x.pop(0)
        if self.cool:
            self.cool-=1
        if self.mode=="base" or self.p or self.pending or self.cool or len(self.x)<WINDOW:
            return
        self.age+=1
        if self.age%16!=1:
            return
        if self.mode=="D":
            self.pending=next((p for p in (24,17) if self.x[-p:]==self.x[-2*p:-p]),0)
            return
        methods="HJI" if self.mode=="M" else self.mode
        for name in methods:
            # Charge the elapsed analysis cost against observed foreground parsing.
            # One initial sample of each method is allowed. No future workload data.
            if self.mode=="M" and name!="H" and self.estimate[name] and (
                    self.analysis+self.estimate[name]>.03*self.miss_ns or
                    self.estimate[name]>4*self.miss_ns/max(1,self.misses)):
                self.calls["skip_"+name]+=1
                continue
            t=clock()
            p={"H":simple,"J":correlation,"I":spectral}[name](self.x)
            dt=clock()-t
            self.estimate[name]=max(dt,self.estimate[name]*.8)
            self.analysis+=dt
            self.calls[name]+=1
            if p:
                self.pending=p
                self.ok=self.tried=0
                self.calls["offer_"+name]+=1
                break
        if self.mode=="M" and not self.pending:
            self.failures+=1
            self.cool=min(64,16*self.failures)

    def predict(self):
        return self.x[-self.p] if self.p else None


def symbols(text):
    tree=ast.parse(text)
    items=[]
    for n in ast.walk(tree):
        if isinstance(n,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)):
            items.append((n.name,n.lineno,n.end_lineno,tuple(sorted({
                ast.unparse(c.func) for c in ast.walk(n) if isinstance(c,ast.Call)}))))
    return tuple(sorted(items))


def inspect_file(root,name):
    text,pin=read(root,name)
    return text,(name,hashlib.sha256(text.encode()).digest(),pin)


def prepare(root,name):
    start=clock()
    text,pin=inspect_file(root,name)
    return pin,symbols(text),len(text.encode()),clock()-start


class Index:
    """Fixed, operator-owned synthetic directory. Every returned entry is rechecked."""
    def __init__(self,root,allowed,pool,mode):
        self.root=root
        self.allowed=frozenset(allowed)
        self.pool=pool
        self.router=None
        self.guard=None
        if mode in ("guard","guard2","guardF","safe6","safe7","safe8"):
            from speed_router import Guard
            self.guard=Guard(mode)
            mode="route"
        if isinstance(mode,tuple):
            from speed_router import Router
            self.router=Router(*mode)
            mode="route"
        self.retain=mode in ("keepH","keepM","mru","route")
        self.eviction=mode
        mode={"route":"base","keepH":"H","keepM":"M","mru":"base"}.get(mode,mode)
        self.full=mode=="full"
        self.paired=mode!="serial"
        self.sel=Selector("base" if self.full else "M" if mode=="serial" else mode)
        self.cache=OrderedDict()
        self.work=None
        self.stats=Counter()
        self.closed=False

    def drain(self):
        if self.work:
            f=self.work
            self.work=None
            try:
                record=f.result(timeout=15)
            except (FileNotFoundError,PermissionError,ValueError,SyntaxError):
                # A speculative file can change or disappear before it is needed.
                # A requested file still goes through normal validation below.
                self.stats["invalidated"]+=1
                return None
            self.stats["bytes"]+=record[2]
            self.stats["worker_ns"]+=record[3]
            return record

    def close(self):
        self.closed=True
        self.cache.clear()
        self.drain()

    def lookup(self,name,*,last=False):
        if self.closed or name not in self.allowed:
            raise PermissionError("scope")
        prior=self.drain()
        start=clock()
        text,pin=inspect_file(self.root,name)
        self.stats["read_ns"]+=clock()-start
        self.stats["bytes"]+=len(text.encode())
        if self.router:
            self.router.step(name)
        self.sel.step(name)
        forecast=self.sel.predict()
        entry=self.cache.pop(name,None)
        cached=entry is not None and entry[0]==pin
        ready=prior is not None and prior[0]==pin
        # Submit only when the foreground has independent CPU work to overlap.
        if (not self.retain and not last and forecast in self.allowed and forecast!=name and forecast not in self.cache
                and (not self.paired or not (ready or cached))):
            self.work=self.pool.submit(prepare,self.root,forecast)
            self.stats["sent"]+=1
        if cached:
            value=entry[1]
            self.stats["cache"]+=1
        elif ready:
            value=prior[1]
            self.stats["use"]+=1
        else:
            t=clock()
            value=symbols(text)
            self.sel.miss_ns+=clock()-t
            self.sel.misses+=1
        start=clock()
        again,actual=inspect_file(self.root,name)
        self.stats["read_ns"]+=clock()-start
        self.stats["bytes"]+=len(again.encode())
        if actual!=pin or again!=text:
            raise ValueError("file changed during indexing")
        if not self.full:
            if len(self.cache)==4:
                if self.guard or self.router:
                    keys=[*self.cache,name]
                    victim=self.guard.evict(keys,self.sel.x) if self.guard else self.router.evict(keys)
                    if victim==name:
                        self.stats["bypass"]+=1
                        return value
                    del self.cache[victim]
                elif self.eviction=="mru":
                    self.cache.popitem(last=True)
                elif self.retain and self.sel.p:
                    # Forecast only from previously observed keys. The new analysis
                    # may be returned without retaining it when it is farthest away.
                    cycle=self.sel.x[-self.sel.p:]
                    def distance(k):
                        return cycle.index(k) if k in cycle else len(cycle)
                    victim=max([*self.cache,name],key=distance)
                    self.stats["decisions"]+=1
                    if victim==name:
                        self.stats["bypass"]+=1
                        return value
                    del self.cache[victim]
                else:
                    self.cache.popitem(last=False)
            self.cache[name]=(pin,value)
        return value
