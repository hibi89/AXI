"""Optional Tk front end. The default offline path never contacts a model."""
from .zero import EXAMPLES, answer, explain, verify_answer

INK="#182735"
PAPER="#f4f5f2"
TEAL="#087762"
AMBER="#9c4b19"
MUTED="#566772"
LINE="#d4dedb"
WHITE="#ffffff"


def display_number(v):
    return f"{v:,}"


def build(root):
    import tkinter as tk
    from tkinter import font

    root.title("AX ZERO  ·  오프라인 반례 검산")
    root.configure(bg=PAPER)
    root.minsize(720,555)
    root.geometry("%dx%d" % (min(1100,max(720,root.winfo_screenwidth()-92)),
                            min(755,max(555,root.winfo_screenheight()-120))))
    available=set(font.families(root))
    face=next((s for s in ("Malgun Gothic","Apple SD Gothic Neo","Noto Sans CJK KR","Noto Sans KR")
               if s in available),"TkDefaultFont")
    def style(size=11,strong=False):
        return (face,size,"bold" if strong else "normal")

    def label(parent,text,size=10,bold=False,fg=INK,**opts):
        return tk.Label(parent,text=text,fg=fg,bg=parent["bg"],font=style(size,bold),
                        anchor="w",justify="left",**opts)

    def button(parent,text,callback,primary=False):
        return tk.Button(parent,text=text,command=callback,font=style(10,True),
                         bg=TEAL if primary else "#e9efec",fg=WHITE if primary else INK,
                         activebackground="#055a4a" if primary else "#d7e7df",
                         activeforeground=WHITE if primary else INK,
                         relief="flat",bd=0,padx=10,pady=7,cursor="hand2",takefocus=True)

    def editor(parent,height,read=False):
        box=tk.Frame(parent,bg=WHITE,highlightbackground=LINE,highlightthickness=1)
        box.pack(fill="both",expand=True)
        scroll=tk.Scrollbar(box,orient="vertical",bd=0)
        scroll.pack(side="right",fill="y")
        content=tk.Text(box,height=height,width=20,wrap="word",relief="flat",bd=0,padx=13,pady=12,
                        bg=WHITE,fg=INK,insertbackground=INK,selectbackground=TEAL,
                        selectforeground=WHITE,spacing2=4,spacing3=4,font=style(11),
                        undo=not read,yscrollcommand=scroll.set)
        content.pack(fill="both",expand=True)
        scroll.configure(command=content.yview)
        return content

    top=tk.Frame(root,bg=INK,padx=24,pady=14)
    top.pack(fill="x")
    label(top,"AX ZERO",15,True,WHITE).pack(side="left")
    label(top,"  /  수량 검산",11,False,"#c1cdd3").pack(side="left")
    label(top,"●  오프라인",10,True,"#85e0bd").pack(side="right")
    frame=tk.Frame(root,bg=PAPER,padx=20,pady=15)
    frame.pack(fill="both",expand=True)
    frame.grid_columnconfigure(0,weight=10,uniform="pair")
    frame.grid_columnconfigure(1,weight=11,uniform="pair")
    frame.grid_rowconfigure(0,weight=1)
    left=tk.Frame(frame,bg=PAPER)
    left.grid(row=0,column=0,sticky="nsew",padx=(0,10))
    right=tk.Frame(frame,bg=WHITE,highlightbackground=LINE,highlightthickness=1,padx=16,pady=14)
    right.grid(row=0,column=1,sticky="nsew",padx=(10,0))
    label(left,"계산할 문제와 조건",14,True).pack(fill="x",pady=(2,4))
    label(left,"수량을 바꾸거나 다른 예시를 선택하세요.",10,False,MUTED).pack(fill="x")
    samples=tk.Frame(left,bg=PAPER)
    samples.pack(fill="x",pady=10)
    question=editor(left,5)
    label(left,"비교할 예상 수량  ·  선택",10,True).pack(fill="x",pady=(10,3))
    claim=tk.StringVar(master=root)
    proposed=tk.Entry(left,textvariable=claim,font=style(),bg=WHITE,fg=INK,relief="flat",
                      highlightthickness=1,highlightbackground=LINE,highlightcolor=TEAL)
    proposed.pack(fill="x",ipady=6)
    label(left,"여러 답은 쉼표로 구분하세요. 예) 6, 6, 6",9,False,MUTED).pack(fill="x",pady=4)
    actions=tk.Frame(left,bg=PAPER)
    actions.pack(fill="x",pady=(5,0))
    header=tk.Frame(right,bg=WHITE)
    header.pack(fill="x")
    state=label(header,"계산 결과",11,True,TEAL)
    state.pack(side="left")
    number=label(right,"",24,True)
    number.pack(fill="x",pady=(4,10))
    details=editor(right,6,True)
    note=label(right,"입력 내용은 이 기기에서만 처리합니다.",9,False,MUTED)
    note.pack(fill="x",pady=(9,0))

    def write(text):
        details.configure(state="normal")
        details.delete("1.0","end")
        details.insert("1.0",text)
        details.configure(state="disabled")

    def reset(*_):
        state.configure(text="계산 전",fg=MUTED)
        number.configure(text="—",fg=INK)
        write("문제와 조건을 입력한 뒤 계산을 눌러 주세요.")
        note.configure(text="Ctrl + Enter로도 계산할 수 있습니다.")
        copy.configure(state="disabled")

    def modified(_=None):
        if question.edit_modified():
            question.edit_modified(False)
            reset()

    def calculate(_=None):
        question.edit_modified(False)
        text=question.get("1.0","end-1c")
        raw=proposed.get().strip()
        try:
            if raw and (len(raw)>132 or any(not v.strip().isascii() or not v.strip().isdigit()
                                             for v in raw.split(","))):
                raise ValueError
            claims=[int(v) for v in raw.split(",")] if raw else []
            result=answer(text,claims,lab=True)
            if result["status"]!="SOLVED":
                state.configure(text="조건 확인 필요",fg=AMBER)
                number.configure(text="계산 보류",fg=AMBER)
                write(result["message"]+"\n\n입력 예시\n"+EXAMPLES[0])
                note.configure(text="확실하지 않은 값은 비워 둡니다.")
                copy.configure(state="disabled")
            else:
                if not verify_answer(text,result):
                    raise ArithmeticError
                corrected=result["audit"]["corrected"]
                count=result["contract"]["kind"]=="count"
                state.configure(text="예상 수량 교정" if corrected else "검산 완료",fg=TEAL)
                label=result["contract"].get("unit","세트")
                title="" if count else "최대 "
                number.configure(text=title+display_number(result["value"])+label,fg=INK)
                write((result["contract"]["title"]+"\n" if count else "")+explain(result).split("\n",2)[2])
                note.configure(text="읽어낸 조건이 맞는지 확인하세요.")
                copy.configure(state="normal")
        except (ArithmeticError,ValueError) as exc:
            reset()
            state.configure(text="확인 필요",fg=AMBER)
            write("비교할 값에 0 이상의 정수를 적어 주세요." if isinstance(exc,ValueError)
                  else "계산 검증에 실패했습니다. 수량과 조건을 확인해 주세요.")
        return "break"

    def fill(i):
        question.delete("1.0","end")
        proposed.delete(0,"end")
        if i is None:
            reset()
        else:
            question.insert("1.0",EXAMPLES[i])
            calculate()
        question.focus_set()

    def clipboard():
        root.clipboard_clear()
        root.clipboard_append(number.cget("text")+"\n"+details.get("1.0","end-1c"))
        note.configure(text="결과를 클립보드에 복사했습니다.")

    for i,title in enumerate(("구슬","혼합","두 방식","English")):
        button(samples,title,lambda idx=i:fill(idx)).pack(side="left",padx=(0,4))
    button(actions,"지우기",lambda:fill(None)).pack(side="left")
    button(actions,"계산하고 검증하기",calculate,True).pack(side="right")
    copy=button(header,"결과 복사",clipboard)
    copy.pack(side="right")
    question.bind("<<Modified>>",modified)
    claim.trace_add("write",reset)
    proposed._claim=claim
    proposed.bind("<Return>",calculate)
    root.bind("<Control-Return>",calculate)
    fill(0)
    return dict(question=question,proposed=proposed,number=number,details=details,
                copy=copy,calculate=calculate,fill=fill,state=state)


def launch():
    try:
        import tkinter as tk
    except ImportError:
        print("Tk를 사용할 수 없습니다. 명령행에서 axi zero --demo를 실행하세요.")
        return 2
    try:
        root=tk.Tk()
    except tk.TclError:
        print("화면에 연결할 수 없습니다. 명령행에서 axi zero --demo를 실행하세요.")
        return 2
    build(root)
    root.mainloop()
    return 0
