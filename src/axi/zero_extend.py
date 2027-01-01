"""R014 local synthesis. Inputs are labelled examples, never benchmark task IDs."""
import itertools
import keyword
import re
from .zero_repair import diagnose, hybrid


def numeric_terms(keys):
    for a,b in itertools.permutations(keys,2):
        for op in ("+", "-", "*", "//", "%"):
            yield f"({a}{op}{b})"
        yield f"abs({a}-{b})"
        yield f"min({a},{b})"
        yield f"max({a},{b})"


def rounded(keys):
    # Round measurements or differences to a variable quantum, optionally
    # shift a count, clip negatives or convert back to physical units.
    for step in keys:
        rest=[k for k in keys if k!=step]
        values=rest+[f"({a}-{b})" for a,b in itertools.permutations(rest,2)]
        for value in values:
            for count in (f"({value}//{step})",f"(({value}+{step}-1)//{step})"):
                for shift in ("","-1","-2","+1","+2"):
                    core=f"({count}{shift})"
                    for view in (core,f"max(0,{core})"):
                        yield view
                        yield f"({view}*{step})"


def candidates(pairs):
    keys=sorted(pairs[0][0])
    if any(not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,47}",k)
           or keyword.iskeyword(k) or k in ("item","offset") for k in keys):
        return
    nums=[k for k in keys if all(type(x[k]) is int for x,y in pairs)]
    lists=[k for k in keys if all(type(x[k]) is list for x,y in pairs)]
    if len(nums)>4 or len(lists)>1 or len(nums)+len(lists)!=len(keys):
        return
    outputs={type(y) for _,y in pairs}
    if lists:
        arr=lists[0]
        types={type(t) for x,_ in pairs for t in x[arr]}
        if types=={str}:
            for term in ("item","strip(item)","lower(item)","lower(strip(item))"):
                for cond in (""," if item"," if strip(item)"):
                    base=f"[{term} for item in {arr}{cond}]"
                    for op1,op2 in itertools.permutations(("sorted","distinct","len"),2):
                        yield f"{op1}({op2}({base}))"
        elif types=={int} and len(nums)<=2:
            for term in rounded(nums+["item"]):
                yield f"[{term} for item in {arr}]"
        return
    if outputs=={list}:
        for size,limit in itertools.permutations(nums,2):
            for term in (size,"offset",f"{limit}-offset",f"min({size},{limit}-offset)"):
                yield f"[{term} for offset in range(0,{limit},{size})]"
        return
    if outputs!={int}:
        return
    yield from rounded(nums)
    # Generic short expressions involving independent pairs of fields.
    for a,b in itertools.combinations(nums,2):
        others=[k for k in nums if k not in (a,b)]
        for left in numeric_terms([a,b]):
            for right in itertools.chain(others,numeric_terms(others)):
                for op in ("+","-","*","//","%"):
                    yield f"({left}{op}{right})"
                    yield f"({right}{op}{left})"
    for left in numeric_terms(nums):
        for k in nums+["2","10","60","100","1000"]:
            yield f"({left}//{k})"
            yield f"(({left}+{k}-1)//{k})"
            yield f"({left}%{k})"
            yield f"({left}*{k})"


    # Both operands may depend on one shared field. Keep this after the
    # original grammar so an already accepted proposal is never displaced.
    for shared in nums:
        for a,b in itertools.permutations([x for x in nums if x!=shared],2):
            for left in ("+","-","*"):
                for right in ("+","-","*"):
                    for outer in ("//","%","+","-"):
                        yield f"(({a}{left}{shared}){outer}({b}{right}{shared}))"


def extend(first,retry,examples):
    if not examples:
        raise ValueError("missing evidence")
    legacy,_,_=hybrid(first,retry,examples[:5])
    info={"initial":diagnose(first,examples)["kind"],"tested":0}
    info["prior"]=diagnose(legacy,examples)["kind"] if legacy else "no_candidate"
    if legacy and info["prior"]=="pass":
        return legacy,dict(info,action="retain")
    base,actions,_=hybrid(first,retry,examples)
    if base:
        return base,dict(info,action="refit",edits=actions)
    for i,expr in enumerate(itertools.islice(candidates(examples),6000),1):
        info["tested"]=i
        if diagnose(expr,examples)["kind"]=="pass":
            return expr,dict(info,action="synthesize")
    return None,dict(info,action="abstain")
