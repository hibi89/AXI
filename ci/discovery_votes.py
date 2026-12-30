"""Budgeted disagreement based on value vectors, not textual vote count."""
from collections import Counter
from discovery_questions import Program,predict,canonical


def observe(expressions,inputs):
    plans = [Program(e) for e in expressions]
    return [tuple(predict(program,x) for x in inputs) for program in plans]


def select(matrix,remaining,available,policy):
    if not remaining or not available:
        return None
    if policy=="random":
        return available[0]
    mode = policy.removesuffix("_safe")
    rows = [matrix[i] for i in remaining]
    if mode=="distinct":
        rows = list(dict.fromkeys(rows))
    if mode not in ("weighted","distinct","challenge"):
        raise ValueError("unknown policy")
    def rank(j):
        counts = Counter(row[j] for row in rows)
        dispersion = len(rows)**2-sum(v*v for v in counts.values())
        if mode=="challenge":
            return (len(rows)-counts[rows[0][j]],dispersion)
        return (dispersion,len(counts))
    best = max(available,key=rank)
    return best if rank(best)[0] else None


def resolve(matrix,policy,query,budget):
    remaining = list(range(len(matrix)))
    available = list(range(len(matrix[0]))) if matrix else []
    questions = []
    while len(questions)<budget:
        j = select(matrix,remaining,available,policy)
        if j is None:
            break
        value = canonical(query(j))
        questions.append(j)
        available.remove(j)
        remaining = [i for i in remaining if matrix[i][j]==value]
    classes = len({matrix[i] for i in remaining})
    chosen = remaining[0] if remaining and (classes==1 or not policy.endswith("_safe")) else None
    return chosen,questions,classes
