"""Public synthetic mini-projects. Evaluator-only functions must not be passed to solvers."""
from itertools import product
from random import Random
from axi.task import digest,canonical

NUM = (-9,-4,-2,-1,0,1,2,3,4,5,6,7,8,9,10,11,12,13,15,16,18,19,20,21,23,24,27,30,31,42,50)
POS = tuple(i for i in NUM if i>0)
NONNEG = (0,)+POS
WORDS = ("","a","Ab","aa","cab","ABC","가","이름","a b","e-3","blue","M","12","000"," A ","Ω")
ARRAY = [list(v) for n in range(5) for v in product((-3,0,1,2,6),repeat=n)]


def properties():
    return [
      ("kiln","Return degrees above the lower safe bound, never below zero.",
       "temp floor","min(0, temp - floor)",(NUM,NUM),lambda temp,floor:temp-floor if temp>floor else 0),
      ("fence","Return the perimeter of a rectangular yard with width w and height h.",
       "w h","2 * (w * h)",(POS,POS),lambda w,h:w+h+w+h),
      ("seats","Return the fewest full or partial buses for people with positive bus size.",
       "people size","people // size",(NONNEG,POS),lambda people,size:len(range(0,people,size))),
      ("signal","Return True when left and right have opposite signs. Zero has no sign.",
       "left right","left * right <= 0",(NUM,NUM),lambda left,right:(left<0<right or right<0<left)),
      ("offset","Return the clock hour reached after adding shift hours to hour on a 24 hour clock.",
       "hour shift","(hour - shift) % 24",(range(24),NUM),lambda hour,shift:divmod(hour+shift,24)[1]),
      ("align","Return the shorter distance on a straight line from point p to mark a or b.",
       "p a b","max(abs(p-a), abs(p-b))",(NUM,NUM,NUM),lambda p,a,b:sorted([abs(a-p),abs(b-p)])[0]),
      ("splice","Return the last n characters of text, or the empty string when n is zero.",
       "text n","text[-n:]",(WORDS,range(7)),lambda text,n:text[max(0,len(text)-n):]),
      ("mirror","Return whether text is a palindrome ignoring letter case.",
       "text","text == text[::-1]",(tuple(s+t for s,t in product(WORDS,repeat=2))+("AbA","aA","ABa","Ωω"),),
       lambda text:list(text.lower())==list(reversed(text.lower()))),
      ("badge","Build code from the first character of each nonempty word, retaining case and order.",
       "words","join('', [w[-1] for w in words if w])",
       ([list(v) for v in product(WORDS[:8],repeat=3)],),lambda words:"".join(w[:1] for w in words)),
      ("ramp","Return consecutive differences, each element minus its predecessor.",
       "seq","[seq[i-1]-seq[i] for i in range(1,len(seq))]",(ARRAY,),
       lambda seq:[b-a for a,b in zip(seq,seq[1:])]),
      ("odd-squares","Sum the squares of the odd integers in seq.",
       "seq","sum([x*x for x in seq if x%2==0])",(ARRAY,),
       lambda seq:sum(v**2 for v in seq if v%2)),
      ("rotate","Rotate a nonempty list seq to the left by k places wrapping around.",
       "seq k","seq[k:] + seq[:k]",(ARRAY[1:],NONNEG),
       lambda seq,k:[seq[(j+k)%len(seq)] for j in range(len(seq))])]


def transfer():
    return [
      ("triangle","Return True if positive lengths a, b and c can form a nondegenerate triangle.",
       "a b c","a+b>c",(POS,POS,POS),lambda a,b,c:sum([a,b,c])>2*max(a,b,c)),
      ("band","Clamp level to the inclusive range from zero through cap.",
       "level cap","max(0,max(level,cap))",(NUM,POS),lambda level,cap:0 if level<0 else cap if level>cap else level),
      ("tile","Return number of square floor tiles wholly inside a width by height area, aligned side by side.",
       "width height side","(width * height) // (side * side)",(POS,POS,POS),
       lambda width,height,side:len(range(side,width+1,side))*len(range(side,height+1,side))),
      ("residue","Number of units to add to n to reach a multiple of d, zero if already divisible.",
       "n d","n % d",(NONNEG,POS),lambda n,d:next(z for z in range(d) if (n+z)%d==0)),
      ("elevator","Return travel distance going from a to b then from b to c.",
       "a b c","abs(a-b) - abs(b-c)",(NUM,NUM,NUM),lambda a,b,c:max(a,b)-min(a,b)+max(b,c)-min(b,c)),
      ("track","Return how many whole laps and remaining meters for distance and positive length, in a two element list.",
       "distance length","[distance % length, distance // length]",(NONNEG,POS),
       lambda distance,length:list(divmod(distance,length))),
      ("prefix","Return True if text begins with token ignoring case, including empty token.",
       "text token","lower(text[:len(token)]) == token",(WORDS,WORDS),lambda text,token:text.lower().startswith(token.lower())),
      ("repeat","Return the first text followed by n more copies without a separator.",
       "text n","join('',[text for i in range(n)])",(WORDS,range(8)),lambda text,n:text*(n+1)),
      ("trim-tail","Return all elements except the last two, preserving order.",
       "seq","seq[:-1]",(ARRAY,),lambda seq:list(reversed(list(reversed(seq))[2:]))),
      ("spread","Return largest minus smallest element of seq or zero for an empty list.",
       "seq","min(seq) - max(seq) if seq else 0",(ARRAY,),lambda seq:sorted(seq)[-1]-sorted(seq)[0] if seq else 0),
      ("indices","Return zero-based positions where seq is strictly larger than limit.",
       "seq limit","[seq[i] for i in range(len(seq)) if seq[i] > limit]",(ARRAY,NUM),
       lambda seq,limit:[i for i,v in enumerate(seq) if v>limit]),
      ("pairwise","Return a list of sums at each corresponding position up to the shorter input length.",
       "xs ys","[xs[i]+ys[i] for i in range(max(len(xs),len(ys)))]",(ARRAY[:156],ARRAY[:156]),
       lambda xs,ys:[x+y for x,y in zip(xs,ys)])]


def dataset(group):
    from axi.expression import Program
    from axi.backend40 import ERRORS
    assert group in ("properties","transfer")
    rows = properties() if group=="properties" else transfer()
    packets,judge = [],{}
    for key,request,names,broken,domains,fn in rows:
        fields = names.split()
        candidates = list(product(*domains))
        Random(10701+sum(key.encode())).shuffle(candidates)
        samples = []
        seen = set()
        prog = Program(broken)
        bad = []
        for args in candidates:
            x = dict(zip(fields,args))
            k = digest(x)
            if k in seen:
                continue
            seen.add(k)
            expected = fn(*args)
            samples.append([x,expected])
            try:
                mismatch = canonical(prog.run(x))!=canonical(expected)
            except ERRORS:
                mismatch = True
            if mismatch:
                bad.append(len(samples)-1)
            if len(samples)>=128 and len(bad)>=3:
                break
        assert len(samples)>=64 and len(bad)>=3,key
        good = [i for i in range(len(samples)) if i not in bad]
        ids = [bad[0],bad[1]]
        for i in good+bad[2:]:
            if len(ids)==4:
                break
            ids.append(i)
        hidden = [i for i in range(len(samples)) if i not in ids]
        if bad[2] not in hidden[:60]:
            alt = next(i for i in bad if i in hidden)
            hidden.remove(alt)
            hidden.insert(0,alt)
        packets.append(dict(request=request,inputs=fields,source=broken,examples=[samples[i] for i in ids]))
        judge[key] = [samples[i] for i in hidden[:60]]
    return list(zip(judge,packets)),judge
