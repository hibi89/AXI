"""Freeze two-question comparison before introducing a new cohort."""
from discovery_algebra import enumerate_plans
from discovery_edits import search
from discovery_votes import observe,resolve
from discovery_solver import fitness,propose


def decide(t,xs,answer,mode,session):
    calls = session.attempts
    options = []
    if mode!="direct":
        options = [e for _,e in search(t,True)[1]]
        if mode!="edit":
            options.extend(enumerate_plans(t)[0])
    route = "search"
    if not options:
        route = "model"
        expr,info = propose(t,"direct",session)
        if expr and fitness(expr,t["examples"])==4:
            options.append(expr)
    questions = []
    if options and mode in ("split","check"):
        matrix = observe(options,xs)
        i,questions,_ = resolve(matrix,"challenge_safe",lambda j:answer(xs[j]),2)
        if i is not None and mode=="check" and len(questions)<2:
            for j in range(len(xs)):
                if j in questions:
                    continue
                questions.append(j)
                if not fitness(options[i],[(xs[j],answer(xs[j]))]):
                    i = None
                    break
                if len(questions)==2:
                    break
    else:
        i = 0 if options else None
    return (None if i is None else options[i]),route,session.attempts-calls,len(questions),len(options)
