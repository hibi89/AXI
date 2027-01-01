"""Native Windows desk. All workspace actions are explicit, including resume."""
from pathlib import Path
import json,os,queue,sys,threading
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from tkinter.scrolledtext import ScrolledText
from .desk_sections import Paused
from .desk_kit import prepare,present,MODEL
from .desk_store import Workspace,read,unpack,EDITION,TYPES

NAMES=dict(zip(TYPES,("업무 검산","중복 정산","Python 수정","문서 교체","로컬 초안","자동 선택")))
STATES={"READY":"대기","HOLD":"보류","DRAFT":"초안","SOLVED":"검산 완료","APPLIED":"사본 저장",
        "WRITING":"저장 확인","RESTORING":"복구 확인","REVIEW":"수동 확인","RESTORED":"복구 완료"}
SAMPLES={
 "auto":("이용권이 있으면 입장이 가능하다. 입장이 불가능하다. 이용권이 있나요?","",""),
 "work":("응답이 긴급이거나 지연이 15분을 넘는 건 몇 건일까? 단, 이미 종료된 건 제외해.",
         "응답,지연,상태\n긴급,2분,접수\n보통,15분,접수\n보통,16분,접수\n긴급,42분,종료",""),
 "settle":("거래처별로 전표 번호를 따로 세 줘","거래처,전표,금액\n바다,A,100\n바다,A,100\n산,A,100\n산,B,50",""),
 "repair":("예시대로 고쳐 줘","def eligible(score):\n    return score > 80\n","79 → 거짓\n80 → 참\n81 → 참"),
 "edit":("“금요일”을 “목요일”로 바꿔 줘","회의 일정\n다음 회의는 금요일 오전입니다.\n",""),
 "draft":("회의 내용을 두 문장으로 요약해 줘.","책자 인쇄는 수요일에 마치고 금요일에 전시합니다.","")}
TIPS={"auto":"무엇을 맡길지 적어 주세요. 규칙과 자료를 먼저 확인하고 문안이나 요약은 선택한 모델로 처리합니다.",
      "work":"표·메모를 붙이거나 자료 없이 규칙, 작업 순서, 일대일 배정을 질문하세요.",
      "settle":"거래처,전표,금액 세 열의 CSV·TSV 또는 JSON 배열. 같은 전표의 금액이 다르면 보류합니다.",
      "repair":"정수 비교 또는 두 수의 합·차·곱을 반환하는 함수를 검사합니다. 파일 자체는 실행하지 않습니다.",
      "edit":"문서에서 한 번만 나오는 문장을 큰따옴표로 감싸 요청하세요. TXT, MD, RST만 지원합니다.",
      "draft":"설치한 로컬 모델이 필요합니다. 초안은 사실 검증 전이며 저장하거나 실행할 지시로 사용하지 않습니다."}
DARK="#13263e"
BLUE="#1652ba"
TEXT="#152940"
MUTE="#485f76"
BG="#edf2f7"
WHITE="#ffffff"
FONT="Malgun Gothic" if os.name=="nt" else "NanumGothic"

def put(widget,text,lock=False):
    widget.configure(state="normal")
    widget.delete("1.0","end")
    widget.insert("1.0",text)
    if lock:widget.configure(state="disabled")

def val(widget):
    return widget.get("1.0","end-1c")

class Desk:
    def __init__(self,root,store):
        self.root=root
        self.store=store
        self.events=queue.Queue()
        self.busy=False
        self.stop=False
        self.selected=None
        self.path=""
        self.rows=[]
        self.models=[]
        self.root.title(EDITION+"   ·   개인 작업실")
        root.configure(bg=BG)
        root.option_add("*Font",(FONT,10))
        root.geometry("%dx%d"%(min(1190,root.winfo_screenwidth()-32),min(805,root.winfo_screenheight()-75)))
        root.minsize(890,620)
        root.report_callback_exception=lambda typ,err,tb:messagebox.showerror("확인 필요",str(err)[:360],parent=root)
        root.protocol("WM_DELETE_WINDOW",self.close)
        top=tk.Frame(root,bg=DARK,padx=20,pady=10)
        top.pack(fill="x")
        self.label(top,"AXI",20,"#8bdbdc",True).pack(side="left")
        self.label(top,"   /   개인 작업실",12,WHITE,True).pack(side="left")
        self.progress=self.label(top,"내 PC에만 저장   ·   "+EDITION,10,"#b9d6ee")
        self.progress.pack(side="right")
        base=tk.PanedWindow(root,orient="horizontal",sashwidth=6,bg=BG,bd=0)
        base.pack(fill="both",expand=True,padx=12,pady=12)
        nav=tk.Frame(base,bg=WHITE,padx=10,pady=10)
        left=tk.Frame(base,bg=WHITE,padx=14,pady=10)
        right=tk.Frame(base,bg=WHITE,padx=14,pady=10)
        base.add(nav,minsize=145,width=188,stretch="never")
        base.add(left,minsize=335,width=475)
        base.add(right,minsize=330)
        self.button(nav,"＋  새 업무",self.new,True).pack(fill="x")
        self.label(nav,"작업 기록",11,TEXT,True).pack(anchor="w",pady=(16,4))
        self.list=tk.Listbox(nav,relief="flat",highlightthickness=0,selectbackground="#dfeaff",
                             selectforeground=BLUE,fg=TEXT,activestyle="none",exportselection=False,width=10,height=5)
        self.list.pack(fill="both",expand=True)
        self.list.bind("<<ListboxSelect>>",self.pick)
        self.resume=self.button(nav,"대기 작업 이어서",self.run_pending)
        self.resume.pack(fill="x",pady=3)
        self.kit=self.button(nav,"4B 모델 준비",self.prepare)
        self.kit.pack(fill="x",pady=3)
        self.button(nav,"정산 코드 A · B",self.project).pack(fill="x",pady=3)
        self.button(nav,"작업 폴더 열기",self.open_dir).pack(fill="x",pady=3)
        self.button(nav,"사용법 · 저장 위치",self.help).pack(fill="x",pady=3)
        self.label(left,"업무 맡기기",13,TEXT,True).pack(anchor="w")
        line=self.line(left)
        self.mode=ttk.Combobox(line,state="readonly",values=list(NAMES.values()),width=15)
        self.mode.pack(side="left",fill="x",expand=True)
        self.mode.current(0)
        self.mode.bind("<<ComboboxSelected>>",self.switch)
        self.button(line,"예시 불러오기",self.sample).pack(side="right",padx=(8,0))
        self.tip=self.label(left,"",9,MUTE)
        self.tip.pack(fill="x")
        left.bind("<Configure>",lambda ev:self.tip.configure(wraplength=max(230,ev.width-32)))
        self.label(left,"요청",10,TEXT,True).pack(anchor="w",pady=(6,2))
        self.q=self.box(left,3)
        line=self.line(left)
        self.label(line,"자료",10,TEXT,True).pack(side="left")
        self.button(line,"파일 선택",self.choose).pack(side="right")
        self.button(line,"비우기",self.unlink).pack(side="right",padx=5)
        self.file_hint=self.label(left,"직접 입력 또는 UTF-8 파일",9,MUTE)
        self.file_hint.pack(fill="x")
        self.data=self.box(left,4,True)
        self.caseframe=tk.Frame(left,bg=WHITE)
        self.label(self.caseframe,"검사 예시   ·   한 줄에 입력 → 기대값",9,MUTE).pack(anchor="w")
        self.tests=self.box(self.caseframe,3)
        self.options=tk.Frame(left,bg=WHITE)
        self.options.pack(fill="x")
        line=self.line(self.options)
        self.label(line,"승인 경험",9,MUTE).pack(side="left")
        self.memory=ttk.Combobox(line,state="readonly",width=8)
        self.memory.pack(side="left",fill="x",expand=True,padx=(8,4))
        self.memory.bind("<<ComboboxSelected>>",self.reuse)
        self.button(line,"삭제",self.forget).pack(side="right")
        line=self.line(self.options)
        self.label(line,"모델 선택",9,MUTE).pack(side="left")
        self.model=ttk.Combobox(line,values=["",MODEL,"llama.cpp"],width=12)
        self.model.pack(side="left",fill="x",expand=True,padx=(8,2))
        self.label(line,"빈칸은 내장 검산",9,MUTE).pack(side="right")
        line=self.line(self.options)
        self.submit=self.button(line,"검토 시작    Ctrl + Enter",self.start,True)
        self.submit.pack(side="left",fill="x",expand=True)
        self.add=self.button(line,"대기열에 추가",lambda:self.start(False))
        self.add.pack(side="right",padx=(8,0))
        self.head=self.label(right,"검토 결과",13,TEXT,True)
        self.head.pack(anchor="w")
        self.sub=self.label(right,"원본은 변경하지 않습니다.",9,MUTE)
        self.sub.pack(fill="x",pady=(4,8))
        self.out=self.box(right,8,True)
        line=self.line(right)
        self.apply=self.button(line,"사본 저장",self.commit,True)
        self.undo=self.button(line,"사본 복구",self.restore)
        self.save=self.button(line,"경험 승인",self.learn)
        for btn in (self.apply,self.undo,self.save):btn.pack(side="left",fill="x",expand=True,padx=2)
        line=self.line(right)
        self.copy=self.button(line,"결과 복사",self.clip)
        self.export=self.button(line,"보고서 저장",self.report)
        self.load=self.button(line,"입력 불러오기",self.reopen)
        for btn in (self.copy,self.export,self.load):btn.pack(side="left",fill="x",expand=True,padx=2)
        self.take=self.button(right,"결과를 다음 업무의 자료로",self.next_job)
        self.take.pack(fill="x",pady=2)
        self.store.resume()
        self.refresh()
        self.new()
        if self.rows:self.display(self.rows[0]["id"])
        root.bind("<Control-Return>",lambda e:self.start())
        root.after(125,self.poll)

    def label(self,parent,text,size,color,bold=False):
        return tk.Label(parent,text=text,bg=parent["bg"],fg=color,font=(FONT,size,"bold" if bold else "normal"),
                        anchor="w",justify="left",bd=0)
    def line(self,parent):
        f=tk.Frame(parent,bg=WHITE)
        f.pack(fill="x",pady=4)
        return f
    def button(self,parent,name,fn,active=False):
        return tk.Button(parent,text=name,command=fn,relief="flat",borderwidth=0,padx=7,pady=5,
                         bg=BLUE if active else "#e9f0fa",fg=WHITE if active else "#123c76",
                         activebackground="#c2dcff",activeforeground=DARK,cursor="hand2",font=(FONT,10,"bold"))
    def box(self,parent,h,expand=False):
        t=ScrolledText(parent,width=12,height=h,bg="#f6f9fd",fg=TEXT,wrap="word",bd=0,
                       relief="flat",padx=9,pady=6,spacing1=2,undo=True,font=(FONT,10))
        t.pack(fill="both" if expand else "x",expand=expand)
        return t
    def kind(self):return TYPES[self.mode.current()]
    def switch(self,event=None):
        self.caseframe.pack_forget()
        if self.kind()=="repair":self.caseframe.pack(fill="x",before=self.options)
        self.tip.configure(text=TIPS[self.kind()])
        if self.kind() not in ("work","draft","auto"):self.model.set("")
        if self.kind() in ("draft","auto") and not self.model.get() and present(self.store.root.parent/"models"):
            self.model.set(MODEL)
        self.memory.current(0)
    def unlink(self):
        self.path=""
        put(self.data,"")
        self.file_hint.configure(text="직접 입력 또는 UTF-8 파일")
    def new(self):
        self.mode.current(TYPES.index("auto"))
        self.unlink()
        put(self.q,"")
        put(self.tests,"")
        self.model.set("")
        self.switch()
        self.selected=None
        self.head.configure(text="검토 결과")
        self.sub.configure(text="원본은 변경하지 않습니다.")
        put(self.out,"업무 유형을 고른 다음 요청을 적어 주세요.\n\n처음이라면 ‘예시 불러오기’를 눌러 보세요.\n\n규칙 검산 예시\n이용권이 있으면 입장이 가능하다. 입장이 불가능하다. 이용권이 있나요?\n\n작업을 마치면 이곳에서 결과와 근거를 검토할 수 있습니다. 파일 내용과 요청은 이 PC의 작업 기록에 남습니다.",True)
        self.actions(None,None)
        self.q.focus_set()
    def sample(self):
        q,d,t=SAMPLES[self.kind()]
        self.unlink()
        self.memory.current(0)
        put(self.q,q)
        put(self.data,d)
        put(self.tests,t)
    def project(self,which=None):
        from .desk_mission import ASK
        from .repair import PROJECTS
        if not which:
            answer=messagebox.askyesnocancel("정산 코드 실습","예  ·  A의 CSV 정산 코드를 고칩니다. 검토 후 경험 승인을 눌러 주세요.\n\n아니요  ·  B의 JSON 정산 코드에 같은 기준을 적용합니다.\n\n취소  ·  현재 입력을 유지합니다.")
            if answer is None:return
            which="A" if answer else "B"
        self.new()
        self.mode.current(TYPES.index("repair"))
        self.switch()
        put(self.data,PROJECTS[which][1])
        put(self.q,ASK)
        if which=="B":
            for i,m in enumerate(self.models,1):
                if m["label"].startswith("repair · "+ASK):
                    self.memory.current(i)
                    self.reuse()
                    break
        self.file_hint.configure(text="고정 실습용 사본  ·  "+PROJECTS[which][0])
    def choose(self):
        path=filedialog.askopenfilename(title="UTF-8 파일 선택",filetypes=[("텍스트 자료","*.csv *.tsv *.txt *.json *.md *.py *.rst"),("모든 파일","*")])
        if path:
            s=unpack(read(path))
            self.path=path
            put(self.data,s,True)
            self.file_hint.configure(text="읽기 전용 · "+Path(path).name[:35])
    def refresh(self):
        self.rows=self.store.entries()
        self.list.delete(0,"end")
        for r in self.rows:
            self.list.insert("end",f"#{r['id']}  {STATES[r['status']]}  {NAMES[r['kind']].split()[0]}")
        old=self.memory.get()
        self.models=self.store.memories()
        menu=["새 요청"]+[f"#{x['id']}  {x['label']}" for x in self.models]
        self.memory.configure(values=menu)
        self.memory.current(menu.index(old) if old in menu else 0)
    def chosen(self):
        n=self.memory.current()
        if n>0:return self.models[n-1]["id"]
    def reuse(self,event=None):
        n=self.chosen()
        if n:
            m=self.store.recall(n)
            self.mode.current(TYPES.index(m["task"]))
            self.switch()
            self.memory.current(next(i+1 for i,v in enumerate(self.models) if v["id"]==n))
            self.model.set("")
            put(self.q,"지난번처럼")
            self.tip.configure(text="선택한 조건  ·  "+m["instruction"])
        else:
            put(self.q,"")
            self.switch()
    def forget(self):
        n=self.chosen()
        if n and messagebox.askyesno("경험 삭제","선택한 승인 경험을 삭제할까요? 이전 보고서는 유지됩니다."):
            self.store.forget(n)
            self.refresh()
            self.switch()
    def prepare(self):
        if self.busy:return
        target=self.store.root.parent/"models"
        if not present(target) and not messagebox.askokcancel("4B 모델 준비",
            "GitHub의 llama.cpp b6500과 Hugging Face의 Qwen3-4B Q4_K_M을 이 PC에 내려받습니다.\n\n약 2.51 GB  ·  CPU 사용  ·  별도 API 결제 없음\n데이터 사용 요금이 적용될 수 있습니다. 작업 파일은 보내지 않습니다. 내려받은 뒤 지문을 확인합니다.\n\n"+str(target)):
            return
        self.busy=True
        self.stop=False
        self.submit.configure(state="disabled")
        self.add.configure(state="disabled")
        self.resume.configure(text="준비 중단")
        self.kit.configure(state="disabled")
        self.progress.configure(text="모델 확인 중")
        def run():
            try:
                prepare(target,lambda s:self.events.put(("progress",s)),lambda:self.stop)
                self.events.put(("prepared",None))
            except Exception as e:self.events.put(("error",str(e)[:250]))
            finally:self.events.put(("end",None))
        threading.Thread(target=run,daemon=True).start()
    def start(self,now=True):
        if self.busy:return
        if self.model.get()==MODEL and len(val(self.data).encode())>6000 and self.kind() in ("auto","draft"):
            if not messagebox.askyesno("긴 문서","긴 초안 요청은 여러 구간으로 나눠 처리합니다. 완료한 구간을 이 PC에 저장합니다. 계속할까요?"):return
        if self.path and unpack(read(self.path))!=val(self.data):
            raise ValueError("선택 이후 원본이 바뀌었습니다. 다시 열어 주세요.")
        if self.model.get().strip()==MODEL and not present(self.store.root.parent/"models"):
            raise ValueError("왼쪽 4B 모델 준비 버튼을 누른 뒤 다시 시작하세요.")
        if self.model.get().strip() and self.model.get().strip()!=MODEL and not messagebox.askokcancel("로컬 모델 사용","이 PC의 모델 서버로 질문과 자료가 전달될 수 있습니다. 로컬 전용 서버인지 확인했나요?"):return
        i=self.store.enqueue(self.kind(),val(self.q),data="" if self.path else val(self.data),path=self.path,
            memory=self.chosen(),model=self.model.get(),tests=val(self.tests) if self.kind()=="repair" else "")
        self.refresh()
        self.display(i)
        if now:self.launch([i])
    def run_pending(self):
        if self.busy:
            self.stop=True
            self.progress.configure(text="현재 작업 후 멈춥니다.")
            return
        items=self.store.queue()
        if not items:
            self.progress.configure(text="대기 중인 업무가 없습니다.")
            return
        if any(self.store.get(i)["model"] not in ("",MODEL) for i in items) and not messagebox.askokcancel("대기열","로컬 모델을 사용하는 작업이 있습니다. 이 PC의 서버에 전달할까요?"):return
        self.launch(items)
    def launch(self,items):
        self.busy=True
        self.stop=False
        self.submit.configure(state="disabled")
        self.add.configure(state="disabled")
        self.resume.configure(text="현재 건 후 멈춤")
        self.progress.configure(text=f"{len(items)}건 검토 중")
        def worker():
            try:
                s=Workspace(self.store.root)
                try:
                    for i in items:
                        if self.stop:break
                        s.run(i,notify=lambda note:self.events.put(("progress",note)),stop=lambda:self.stop)
                        self.events.put(("done",i))
                finally:s.close()
            except Paused as e:
                if str(e):self.events.put(("error",str(e)))
            except Exception as e:self.events.put(("error",str(e)[:220]))
            finally:self.events.put(("end",None))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            while True:
                state,i=self.events.get_nowait()
                if state=="done":
                    self.refresh()
                    self.display(i)
                elif state=="progress":self.progress.configure(text=i)
                elif state=="error":messagebox.showerror("처리 중단",i)
                elif state=="prepared":
                    if self.kind() in ("draft","work","auto"):self.model.set(MODEL)
                    messagebox.showinfo("준비 완료","모델 지문을 확인했습니다. 업무 검산 또는 로컬 초안에서 Qwen3-4B · AXI를 선택하세요.")
                else:
                    self.kit.configure(state="normal")
                    self.busy=False
                    self.submit.configure(state="normal")
                    self.add.configure(state="normal")
                    self.resume.configure(text="대기 작업 이어서")
                    self.progress.configure(text=f"검토 종료   ·   대기 {len(self.store.queue())}건")
        except queue.Empty:pass
        finally:self.root.after(120,self.poll)
    def pick(self,event=None):
        positions=self.list.curselection()
        if positions:self.display(self.rows[positions[0]]["id"])
    def actions(self,j,r):
        self.take.configure(state="normal" if r and r["status"] in ("SOLVED","DRAFT") else "disabled")
        flags=[j and j["status"]=="SOLVED" and r and r["after"] is not None,
               j and j["status"]=="APPLIED",j and j["status"] in ("APPLIED","SOLVED") and r and r["rule"],r,r,j]
        for btn,flag in zip((self.apply,self.undo,self.save,self.copy,self.export,self.load),flags):
            btn.configure(state="normal" if flag else "disabled")
    def display(self,i):
        j=self.store.get(i)
        self.selected=i
        r=self.store.result(i) if j["response"] else None
        self.head.configure(text=f"#{i}    {STATES[j['status']]}",fg=BLUE if j["status"]!="HOLD" else "#a64915")
        self.sub.configure(text=NAMES[j["kind"]]+"   ·   "+(Path(j["file"]).name[:23] if j["file"] else "직접 입력")+
                           (f"   ·   모델 {r['calls']}회" if r and "calls" in r else ""))
        msg=j["q"]+"\n\n"+(r["summary"] if r else "대기 작업 이어서 버튼으로 검토하세요.")
        if j["status"] in ("APPLIED","RESTORED"):msg+="\n\n작업 사본\n"+str(self.store.path(j))
        if j["status"]=="REVIEW":msg+="\n\n자동 복구를 멈췄습니다. 작업 폴더의 두 사본을 확인하세요."
        put(self.out,msg,True)
        self.paint()
        self.actions(j,r)
    def paint(self):
        self.out.tag_configure("add",foreground="#09694d",background="#ddf5eb")
        self.out.tag_configure("remove",foreground="#9b302a",background="#ffe9e7")
        self.out.tag_configure("heading",foreground="#174a89",font=(FONT,11,"bold"))
        self.out.tag_configure("quiet",foreground=MUTE)
        for n,line in enumerate(val(self.out).splitlines(),1):
            tag="heading" if n==1 else "quiet" if line.startswith(("---","+++","@@")) else "add" if line.startswith("+") else "remove" if line.startswith("-") else None
            if tag:self.out.tag_add(tag,f"{n}.0",f"{n}.end")
    def commit(self):
        i=self.selected
        if messagebox.askyesno("사본 승인",f"#{i}의 변경을 작업 폴더에 저장할까요? 원본은 유지됩니다."):
            self.store.apply(i)
            self.refresh()
            self.display(i)
    def restore(self):
        i=self.selected
        if messagebox.askyesno("사본 복구",f"#{i}의 작업 사본을 변경 전 상태로 되돌릴까요?"):
            self.store.restore(i)
            self.refresh()
            self.display(i)
    def learn(self):
        i=self.selected
        r=self.store.result(i)
        if messagebox.askyesno("경험 승인",f"#{i}의 요청과 조건을 이 PC의 AXNODE에 보관할까요?\n\n"+r["instruction"][:400]):
            n=self.store.approve(i)
            self.refresh()
            self.progress.configure(text=f"경험 #{n} 저장 완료   ·   승인 경험 목록에서 선택하세요.")
    def next_job(self):
        r=self.store.result(self.selected)
        if r["after"] is not None:text=r["after"]
        elif r["status"]=="DRAFT":text=r["summary"].partition("\n\n")[2]
        else:text=r["summary"]
        origin=self.selected
        self.new()
        self.mode.current(TYPES.index("draft" if r["after"] is None else r["task"]))
        self.switch()
        put(self.data,text)
        self.file_hint.configure(text=f"#{origin} 결과 사본 · 필요하면 직접 수정하세요.")
    def clip(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(val(self.out))
        self.progress.configure(text="결과를 복사했습니다.")
    def report(self):
        p=self.store.export(self.selected)
        messagebox.showinfo("보고서 저장","자료와 요청이 포함될 수 있습니다.\n"+str(p))
    def reopen(self):
        j=self.store.get(self.selected)
        self.mode.current(TYPES.index(j["kind"]))
        self.switch()
        self.unlink()
        put(self.q,j["q"])
        put(self.data,unpack(j["original"]))
        put(self.tests,j["tests"])
        self.model.set("")
        self.file_hint.configure(text="보관한 입력 사본 · 원래 경로와 분리됨")
    def open_dir(self):
        folder=self.store.folder(self.selected) if self.selected else self.store.root
        if os.name=="nt":os.startfile(str(folder))
        else:messagebox.showinfo("저장 위치",str(folder))
    def help(self):
        messagebox.showinfo("AXI 사용법","1. 업무 유형을 고르고 예시를 불러오거나 자료를 넣으세요.\n2. 검토를 시작한 뒤 오른쪽 작업 번호와 결과를 확인하세요.\n3. 변경은 사본 저장을 눌러야 기록됩니다. 원본은 그대로 둡니다.\n4. 경험을 승인한 뒤 다른 자료에서 목록의 경험을 선택하세요.\n\n모델은 선택 사항입니다. 4B 모델 준비를 선택하거나 설치된 로컬 Ollama 이름을 입력하거나 127.0.0.1 포트 18743의 Qwen3 llama.cpp를 선택하세요.\n\n기록에는 원문이 포함됩니다. 다른 사람에게 공유하지 마세요. 앱 종료 후 아래 폴더를 백업하거나 지우면 기록을 관리할 수 있습니다.\n\n"+str(self.store.root))
    def close(self):
        if self.busy:
            self.stop=True
            self.progress.configure(text="현재 건 종료 후 닫아 주세요. 모델도 함께 종료합니다.")
            return
        self.stop=True
        self.store.close()
        self.root.destroy()
