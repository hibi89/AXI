"""Reference-free screening of AXI expressions. No authority to approve a node."""
import ast
from collections import Counter
from .expression import Program
from .task import canonical, digest
from .backend40 import ERRORS


class Normalize(ast.NodeTransformer):
    """Lower only supported method spellings and generator arguments."""
    def visit_Call(self,node):
        self.generic_visit(node)
        if isinstance(node.func,ast.Attribute) and node.func.attr in {"strip","lower","split","count"}:
            node.args.insert(0,node.func.value)
            node.func=ast.Name(node.func.attr,ast.Load())
        if isinstance(node.func,ast.Name) and node.func.id in {"sum","min","max","any","all","sorted"}:
            for i,arg in enumerate(node.args):
                if isinstance(arg,ast.GeneratorExp):
                    node.args[i]=ast.ListComp(arg.elt,arg.generators)
        return node


def normalize(text):
    if not isinstance(text,str) or not 0<len(text)<=2048:
        raise ValueError("source")
    tree=ast.parse(text.strip(),mode="eval")
    if len(list(ast.walk(tree)))>256:
        raise ValueError("too large")
    source=ast.unparse(Normalize().visit(tree))
    Program(source)
    return source


def screen(source,probes,shape):
    """No expected values. The caller supplies only legal inputs and result type."""
    try:
        clean=normalize(source)
        p=Program(clean)
    except ERRORS as err:
        return None,None,dict(issue=type(err).__name__)
    values=[]
    for pos,x in enumerate(probes):
        try:
            value=p.run(x)
        except ERRORS as err:
            return None,None,dict(issue=type(err).__name__,probe=pos)
        if shape in ("int","count") and type(value) is not int:
            return None,None,dict(issue="type",probe=pos)
        if shape=="count" and value<0:
            return None,None,dict(issue="negative",probe=pos)
        if shape in ("ints","strings"):
            want=int if shape=="ints" else str
            if type(value) is not list or any(type(v) is not want for v in value):
                return None,None,dict(issue="element_type",probe=pos)
        values.append(canonical(value))
    return clean,values,dict(issue="pass",signature=digest(values))


def decide(first,second,challenge,probes,shape):
    """A failed test is evidence against a candidate. Agreement is not a proof."""
    if shape not in ("count","int","ints","strings") or not 2<=len(probes)<=128:
        raise ValueError("probe contract")
    candidates=[screen(s,probes,shape) for s in (first,second)]
    left,right=candidates
    witness=None
    if left[1] is not None and right[1] is not None and left[1]!=right[1]:
        witness=next(i for i,(x,y) in enumerate(zip(left[1],right[1])) if x!=y)
    if left[0] is None or right[0] is None or witness is not None:
        if witness is None:
            witness=next((c[2]["probe"] for c in candidates if "probe" in c[2]),0)
        # No candidate answer or grade is included in this third request.
        candidates.append(screen(challenge(probes[witness]),probes,shape))
    votes=Counter(c[2]["signature"] for c in candidates if c[0] is not None)
    winner=next((s for s,count in votes.items() if count>=2),None)
    peers=[c[0] for c in candidates if c[0] is not None and c[2]["signature"]==winner]
    choice=peers[0] if peers else None
    return dict(first=first,clean=left[0],retry=left[0] or right[0],selfcheck=choice),dict(
        diagnostics=[c[2] for c in candidates],witness=witness,agree=len(peers),
        distinct=len(set(peers)),decision="provisional" if choice else "hold")
