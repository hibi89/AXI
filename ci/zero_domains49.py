"""Fresh workflows for the fixed 1.2 release candidate, generated without labels."""
from random import Random

TEMPLATES={
    "workshift":"흐름: {} | 근무 6 3 | 대기 23",
    "selection":"흐름: {} | 화면 18 4 | 근무 3 1 | 포장 8",
    "market":"흐름: {} | 보충 9 4 9 | 화면 10 2 | 포장 6",
    "rounds":"흐름: {} | 포장 11 | 대진 3",
    "switch":"흐름: {} | 포장 27 | 대기 41 | 포장 50",
    "quota":"흐름: {} | 회전 29 17 | 보충 8 2 3 | 근무 2 2",
    "rotation":"흐름: {} | 근무 3 4 | 포장 9 | 대기 31",
    "archive":"흐름: {} | 화면 13 3 | 대진 5 | 회전 12 1 | 보충 2 5 4",
}


def rows(name):
    from axi.zero import parse_question
    from axi.zero_process import line_points,reverse_points
    source=TEMPLATES[name].format(37)
    plan=parse_question(source)[0]
    excluded=set(line_points()+reverse_points(plan.steps))
    random=Random("AX ZERO R049 signed before grading/"+name)
    candidates=[n for n in range(1201,28001) if n not in excluded]
    return [(37,)]+[(n,) for n in random.sample(candidates,64)]
