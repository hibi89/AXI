"""Generate small worlds from the text, then refute arithmetic guesses.

All experiments are local. The finite test set does not prove general validity.
The final quantity always has its own checked witness and upper bound.
"""
import ast
from collections import defaultdict
from functools import lru_cache
from itertools import product
from math import lcm
from .zero_counts import CountPlan, small_counts, solve_count
from .expression import Program
from .zero_engine import Hold, Plan, inequalities, need, solve_plan


def symbols(plan):
    return tuple("abcdefgh"[:len(plan.names)])


def compact_bounds(plan):
    """Discard cuts that are just sums of independent subproblems."""
    for ids,cost in inequalities(plan):
        mask=sum(1<<i for i in ids)
        reached=1<<ids[0]
        while True:
            old=reached
            for group,_ in plan.slots:
                if group & reached and group & ~mask == 0:
                    reached |= group
            if old==reached:
                break
        if reached==mask:
            yield ids,cost


def formula(plan):
    if plan.recipes:
        return None
    terms=[]
    for ids,qty in compact_bounds(plan):
        text=" + ".join(symbols(plan)[i] for i in ids)
        if len(ids)>1:
            text="("+text+")"
        terms.append(text if qty==1 else text+" // "+str(qty))
    return terms[0] if len(terms)==1 else "min("+", ".join(terms)+")"


def micro_world(plan):
    """Construct possible one-unit purchases independently of the flow solver."""
    n=len(plan.names)
    if n>4 or sum(q for _,q in plan.slots)>12 or any(sum(row)>12 for row in plan.recipes):
        return None
    costs=set(plan.recipes) or {(0,)*n}
    for mask,q in plan.slots:
        for _ in range(q):
            costs={tuple(c+int(i==j) for i,c in enumerate(row))
                   for row in costs for j in range(n) if mask & (1<<j)}
            if len(costs)>80:
                return None

    @lru_cache(None)
    def count(x):
        best=0
        for cost in costs:
            if all(a>=b for a,b in zip(x,cost)):
                best=max(best,1+count(tuple(a-b for a,b in zip(x,cost))))
        return best

    radius={1:30,2:10,3:5,4:3}[n]
    cases=list(product(range(radius+1),repeat=n))
    cases.extend(sorted(costs))
    cases.extend(tuple(2*i for i in row) for row in sorted(costs))
    # Keep the search bounded even for dense four-dimensional slot groups.
    if len(costs)>24:
        cases=cases[:96]+sorted(costs)[:20]
    out=[(x,count(x)) for x in dict.fromkeys(cases)]
    count.cache_clear()
    return out


def parse_program(raw,letters):
    """Numerical DSL only. No calls beyond small integer aggregates."""
    need(type(raw) is str and 0<len(raw)<=1024, "formula_size")
    parsed=ast.parse(raw.strip(),mode="eval")
    need(len(list(ast.walk(parsed)))<=140,"formula_size")

    def walk(node):
        if type(node) is ast.Name:
            need(node.id in letters,"formula_symbol")
        elif type(node) is ast.Constant:
            need(type(node.value) is int and node.value.bit_length()<=48,"formula_number")
        elif type(node) is ast.UnaryOp and type(node.op) is ast.USub:
            walk(node.operand)
        elif type(node) is ast.BinOp and type(node.op) in (ast.Add,ast.Sub,ast.Mult,ast.FloorDiv,ast.Mod):
            walk(node.left)
            walk(node.right)
        elif type(node) is ast.Call and type(node.func) is ast.Name and not node.keywords:
            if node.func.id=="lcm":
                need(len(node.args)==2 and all(type(arg) is ast.Name and arg.id in letters
                     for arg in node.args),"formula_periods")
                return
            need(node.func.id in ("min","max","sum","abs") and node.args,"formula_function")
            if len(node.args)==1 and type(node.args[0]) is ast.List:
                need(node.func.id!="abs" and node.args[0].elts,"formula_list")
                for item in node.args[0].elts:
                    walk(item)
            else:
                need(node.func.id=="abs" and len(node.args)==1 or
                     node.func.id in ("min","max") and len(node.args)>=2,"formula_list")
                for item in node.args:
                    walk(item)
        else:
            raise Hold("formula_language")
    walk(parsed.body)
    # lcm is available only on two explicit input variables here. Keep the AXI
    # expression language unchanged; no untrusted function is ever invoked.
    derived={}
    class Lift(ast.NodeTransformer):
        def visit_Call(self,node):
            if node.func.id!="lcm":
                return self.generic_visit(node)
            first,last=(item.id for item in node.args)
            key="period_"+first+last
            derived[key]=(first,last)
            return ast.Name(id=key,ctx=ast.Load())
    program=Program(ast.unparse(Lift().visit(parsed)))
    if not derived:
        return program

    class PeriodProgram:
        def run(self,env):
            data=dict(env)
            for key,(a,b) in derived.items():
                data[key]=lcm(env[a],env[b])
            return program.run(data)
    return PeriodProgram()


def compile_trial(raw,n):
    letters=tuple("abcdefgh"[:n])
    interpreter=parse_program(raw,letters)
    return lambda x:interpreter.run(dict(zip(letters,x)))


def run_lab(plan,stock,proposals):
    need(type(proposals) in (tuple,list) and len(proposals)<=6,"too_many_formulas")
    letters=symbols(plan)
    current=plan.stock(stock)
    count=isinstance(plan,CountPlan)
    compute=solve_count if count else solve_plan
    answer=compute(plan,stock)
    checked=small_counts(plan) if count else micro_world(plan)
    if checked is not None:
        for x,v in checked:
            witness=compute(plan,dict(zip(plan.names,x)))
            if witness["value"]!=v:
                raise ArithmeticError("independent microcase mismatch")
    from .zero_induce import discover
    learned=discover(checked,compile_trial)
    if learned["formula"]:
        try:
            trial=compile_trial(learned["formula"],len(letters))(current)
        except (ValueError,KeyError,TypeError,ArithmeticError,RecursionError):
            trial=None
        if trial!=answer["value"] or type(trial) is not int:
            learned.update(status="current_rejected",formula=None)
    active=None
    if not count and checked:
        from .zero_active import learn,predict
        trace=[]
        active=learn(plan,checked,trace)
        if active and predict(active,current)!=answer["value"]:
            active=None
        if active and learned["formula"]:
            candidate=compile_trial(learned["formula"],len(letters))
            for x in sorted(trace,key=lambda row:(sum(row),row)):
                try:
                    supplied=candidate(x)
                except (ValueError,KeyError,TypeError,ArithmeticError,RecursionError):
                    supplied=None
                exact=predict(active,x)
                if exact!=supplied:
                    independent=compute(plan,dict(zip(plan.names,x)))
                    if independent["value"]!=exact:
                        raise ArithmeticError("frontier mismatch")
                    learned.update(status="probe_rejected",formula=None,
                                   failure=dict(x=list(x),predicted=supplied,actual=exact))
                    break
    cases=dict(checked or [])
    cases[current]=answer["value"]
    results=[]
    collisions=defaultdict(list)
    for idx,raw in enumerate(proposals,1):
        try:
            p=parse_program(raw,letters)
        except (SyntaxError,TypeError,ValueError,RecursionError,OverflowError):
            results.append(dict(status="invalid"))
            continue
        failures=0
        first=None
        proposed=None
        for x,v in cases.items():
            try:
                y=p.run(dict(zip(letters,x)))
            except (ValueError,KeyError,TypeError,ArithmeticError,RecursionError):
                y=None
            if x==current:
                proposed=y
            if y!=v or type(y) is not int:
                failures+=1
                if type(y) is int:
                    collisions[(x,y)].append(idx)
                if first is None:
                    first=dict(stock=dict(zip(plan.names,x)),predicted=y,actual=v)
        results.append(dict(status="refuted" if failures else "consistent_on_samples",
                            predicted=proposed,errors=failures,counterexample=first))
    repeated=[(x,y,ids) for (x,y),ids in collisions.items() if len(ids)>=2]
    # Prefer evidence that implicates the most candidates, then the smallest stock.
    repeated.sort(key=lambda item:(-len(item[2]),sum(item[0]),item[0],item[1]))
    joint=None
    if repeated:
        x,y,ids=repeated[0]
        witness=compute(plan,dict(zip(plan.names,x)))
        need(witness["value"]==cases[x],"witness")
        joint=dict(stock=dict(zip(plan.names,x)),predicted=y,actual=cases[x],
                   candidates=ids,proof=witness["proof"])
        if not count:
            joint.update(allocation=witness["allocation"],remaining=witness["remaining"])
    extra={}
    if count and plan.kind=="flow":
        from .zero_process import infer_line,line_points
        extra["sequence"]=infer_line(checked)
        extra["boundary_probes"]=len(checked)-len(line_points())
    return dict(symbols=dict(zip(letters,plan.names)),induced=learned,active=active,**extra,replacement=plan.rule["formula"] if count else formula(plan),
                microcases=len(checked or []),tested=len(cases),predictions=results,
                shared_cases=len({x for x,_,_ in repeated}),shared=joint,
                unanimous_cases=sum(len(ids)==len(proposals) for x,y,ids in repeated))


def model_formulas(question,plan,model):
    """Ask for guesses before any example is evaluated. No candidate sees a witness."""
    import json
    from .model import ModelError
    from .zero_lang import clean,separate
    # A numerical example tempts the model to bake in the starting inventory.
    # Preserve the user's per-unit phrase, without disclosing stock or a solved plan.
    count=isinstance(plan,CountPlan)
    requirements=plan.rule["english"] if count else separate(clean(question))[1]
    if count and plan.kind=="flow":
        from .zero_process import describe
        requirements+=" "+describe(plan.steps)
    mapping=json.dumps(dict(zip(symbols(plan),plan.names)),ensure_ascii=False)
    messages=(
        "Compute the maximum for any stock. Respect all resource constraints.",
        "Think of bottlenecks over combinations of materials, counting each item only once.",
        "Reason about a tiny boundary case privately, then generalize to every inventory.",
    )
    sources=[]
    statuses=[]
    for message in messages:
        prompt=("Return only a JSON object with string field expression containing one integer formula. "
                "Maximize the number of complete kits. Available stocks are unknown nonnegative INTEGER "
                "VARIABLES "+mapping+". Express the answer in these letters. Use + - * // % min(x,y) "
                "max(x,y) and integer constants. No floating point, attributes, text, loops or code. "
                +message+" Required per complete kit in the user's words: "+
                json.dumps(requirements,ensure_ascii=False)+" /no_think")
        if count:
            intro=("Compute the result for arbitrary inputs.",
                   "Check the first and last valid positions privately before answering.",
                   "Derive a direct integer formula, including exact boundaries.")[len(sources)]
            prompt=("Return only a JSON object with field expression containing a single integer formula. "
                    "Use the variables "+", ".join(symbols(plan))+
                    ". Use only integer literals, + - * // % min max abs and lcm(a,b) for least common multiple. "
                    "No assignment, floating point, attributes or loops. "+intro+" "+requirements+" /no_think")
        try:
            reply=model.generate(prompt)
            ok=(type(reply) is dict and set(reply)=={"expression"} and
                type(reply["expression"]) is str and 1<=len(reply["expression"])<=1024)
            sources.append(reply["expression"] if ok else "")
            statuses.append("received" if ok else "invalid")
        except (ModelError,ValueError,TimeoutError,OSError):
            sources.append("")
            statuses.append("unavailable")
            break
    return sources,statuses
