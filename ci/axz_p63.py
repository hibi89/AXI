"""Label order and constrained decoding. No decisions applied."""
import sys
from axz_p61 import request,runtime
from axz_p62 import suite,evaluate,PROMPT

EN = """Classify this Korean request for duplicate receipts. Output one letter.
A Separate identical receipt numbers across different vendors.
B Merge identical receipt numbers across vendors.
C Unspecified duplicate policy, ask which.
D Negative instruction or extra task, stop.
Request: {text}
Answer:"""


def infer(text,mode):
    prompt = EN if mode=="english" else PROMPT
    labels = "DCBA" if mode=="reversed" else "ABCD"
    lines = prompt.splitlines()
    lines[1:5] = [label+line[1:] for label,line in zip(labels,lines[1:5])]
    message = "\n".join(lines).format(text=text)
    prompt = ("<|im_start|>user\n"+message+" /no_think<|im_end|>\n"
              "<|im_start|>assistant\n<think>\n\n</think>\n\n")
    receipt = request("/completion",dict(prompt=prompt,n_predict=1,temperature=0,
                      seed=613,cache_prompt=False,grammar="root ::= [ABCD]"))
    value = receipt["content"].strip()
    assert value in tuple("ABCD") and not receipt.get("truncated")
    return "ABCD"[labels.index(value)],receipt["timings"]


def run():
    if sys.platform!="linux":
        print('LAB_RESULT {"method":"windows_not_run","tested":0,"missed":0}')
        return
    with runtime() as (child,ms):
        evaluate(suite(),["constrained","reversed","english"],infer,child)
