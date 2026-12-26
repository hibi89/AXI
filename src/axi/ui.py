"""Offline Windows workbench. Operator actions only, no web listener."""
import json
from concurrent.futures import ThreadPoolExecutor
from argparse import Namespace
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk, messagebox

from .__main__ import solve
from .node import Container, MAX_SIZE, bounded
from .registry import search
from .storage import execute, ledger, report, submit, control
from .task import parse, require

INK = "#131b29"
PAPER = "#f3f5f7"
TEAL = "#00655b"


class Desk:
    def __init__(self, window):
        self.window = window
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.pending = self.active = None
        window.protocol("WM_DELETE_WINDOW", self.close)
        window.title("AXI   /   Local Research")
        window.geometry("1120x720")
        window.minsize(920, 570)
        window.configure(bg=PAPER)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", rowheight=34, font=("Segoe UI", 10), background="white",
                        fieldbackground="white", borderwidth=0)
        style.map("Treeview", background=[("selected", TEAL)])
        style.configure("TButton", padding=(10, 7), font=("Segoe UI", 10), background="#e1e8eb")
        top = tk.Frame(window, bg=INK, padx=22, pady=15)
        top.pack(fill="x")
        tk.Label(top, text="A×I    /    연구 작업대", fg="white", bg=INK,
                 font=("Segoe UI", 16, "bold")).pack(side="left")
        tk.Label(top, text="●   로컬 실행   ·   합성 데이터", fg="#82efcf", bg=INK).pack(side="right")
        self.status = tk.StringVar(value="작업 명세 JSON을 열어 검토한 후 실행하세요.")
        tk.Label(window, textvariable=self.status, anchor="w", bg=PAPER, fg=TEAL, padx=20,
                 pady=10).pack(side="bottom", fill="x")
        bar = tk.Frame(window, bg=PAPER, padx=16, pady=12)
        bar.pack(fill="x")
        self.buttons = {}
        for name, action in [("명세 열기", self.open_task), ("실행", self.run),
                             ("일시정지", lambda: self.change("pause")),
                             ("계속", lambda: self.change("resume")),
                             ("취소", lambda: self.change("cancel")),
                             ("결과", self.result), ("새로고침", self.refresh)]:
            button = ttk.Button(bar, text=name, command=lambda f=action: self.guard(f))
            button.pack(side="left", padx=3)
            self.buttons[name] = button
        options = tk.Frame(window, bg=PAPER, padx=18, pady=4)
        options.pack(fill="x")
        tk.Label(options, text="로컬 모델 ID  ·  비우면 모델 호출 없음", bg=PAPER).pack(side="left")
        self.model = ttk.Entry(options, width=22)
        self.model.pack(side="left", padx=8)
        for name, action in [("노드 실행", self.node_run), ("노드 복구", lambda: self.node_run(True)),
                             ("저장소 검수", self.audit)]:
            self.buttons[name] = ttk.Button(options, text=name, command=lambda f=action: self.guard(f))
            self.buttons[name].pack(side="left", padx=3)
        split = ttk.Panedwindow(window, orient="horizontal")
        split.pack(fill="both", expand=True, padx=18)
        self.queue = ttk.Treeview(split, columns=("family", "state"), show="headings", selectmode="browse")
        self.queue.heading("family", text="작업")
        self.queue.heading("state", text="상태")
        self.queue.column("family", width=195)
        self.queue.column("state", width=165)
        self.queue.bind("<<TreeviewSelect>>", lambda _: self.guard(self.detail) if self.queue.selection() else None)
        split.add(self.queue, weight=2)
        self.view = tk.Text(split, bg="white", fg=INK, padx=18, pady=14, wrap="word",
                            font=("Consolas", 11), borderwidth=0, state="disabled")
        split.add(self.view, weight=3)
        tools = tk.Frame(window, bg=PAPER, padx=18, pady=8)
        tools.pack(fill="x")
        self.term = ttk.Entry(tools)
        self.term.pack(side="left", padx=4)
        for name, action in [("경험 검색", lambda: self.show(search(self.term.get()))),
                             ("노드 검사", self.inspect), ("실험 비교", self.compare)]:
            ttk.Button(tools, text=name, command=lambda f=action: self.guard(f)).pack(side="left", padx=3)
        self.refresh()

    def guard(self, action):
        try:
            action()

        except Exception as exc:
            self.status.set("처리 보류   ·   " + type(exc).__name__ + "   ·   상태와 입력을 확인하세요.")

    def show(self, obj):
        self.view.configure(state="normal")
        self.view.delete("1.0", "end")
        self.view.insert("end", json.dumps(obj, ensure_ascii=False, indent=2))
        self.view.configure(state="disabled")

    def selected(self):
        require(self.queue.selection(), "select task")
        return self.queue.selection()[0]

    def refresh(self, select=None):
        self.queue.delete(*self.queue.get_children())
        with ledger() as db:
            rows = db.execute("SELECT t.id,t.spec,r.state FROM tasks t JOIN receipts r ON "
                              "r.seq=(SELECT max(seq) FROM receipts WHERE id=t.id) ORDER BY r.seq DESC")
            for run, spec, state in rows:
                self.queue.insert("", "end", iid=run, values=(parse(spec)["family"], state))
        if select:
            self.queue.selection_set(select)
            self.detail()

    def detail(self):
        run = self.selected()
        with ledger() as db:
            task = parse(db.execute("SELECT spec FROM tasks WHERE id=?", (run,)).fetchone()[0])
        self.show({"contract": task, "trace": report(run)})

    def open_task(self):
        path = filedialog.askopenfilename(filetypes=[("TaskSpec", "*.json")])
        if path:
            self.refresh(submit(parse(bounded(Path(path), 65536))))

    def change(self, state):
        run = self.selected()
        control(run, state)
        self.refresh(run)

    def launch(self, run, callback):
        require(self.pending is None, "active worker")
        self.active = run
        self.pending = self.worker.submit(callback)
        for label in ("실행", "노드 실행", "노드 복구"):
            self.buttons[label].state(["disabled"])
        self.status.set("실행 시작   ·   " + run[:8])
        self.window.after(50, self.poll)

    def run(self):
        from .model import Ollama
        run = self.selected()
        name = self.model.get().strip()
        model = Ollama(name) if name else None
        self.launch(run, lambda: execute(run, lambda task: solve(task, model), model))

    def node_run(self, resume=False):
        from .node import operate
        run = self.selected()
        path = filedialog.askopenfilename(filetypes=[("AXNODE", "*.axnode")])
        if path:
            self.launch(run, lambda: operate(Namespace(file=Path(path), op="run",
                                                     run_id=run, resume=resume)))

    def audit(self):
        from .audit import inspect_store
        self.show(inspect_store())

    def poll(self):
        if not self.pending.done():
            try:
                state = report(self.active)["events"][-1]["state"]
                self.status.set(f"{self.active[:8]}   ·   {state}   ·   일시정지와 취소는 단계 경계에서 적용됩니다.")
                if self.queue.exists(self.active):
                    self.queue.set(self.active, "state", state)
            except Exception as exc:
                self.status.set("상태 조회 대기   ·   " + type(exc).__name__)
            self.window.after(200, self.poll)
            return
        handle, run = self.pending, self.active
        self.pending = self.active = None
        for label in ("실행", "노드 실행", "노드 복구"):
            self.buttons[label].state(["!disabled"])
        self.refresh(run)
        if handle.exception():
            self.status.set("실행 중단   ·   " + type(handle.exception()).__name__)
        else:
            self.status.set(handle.result()["events"][-1]["state"])

    def close(self):
        if self.pending:
            messagebox.showinfo("AXI", "실행 중인 작업을 취소하거나 완료한 뒤 종료하세요.")
            return
        self.worker.shutdown(wait=False)
        self.window.destroy()

    def result(self):
        from .task import digest
        event = report(self.selected())["events"][-1]
        key = event["detail"].get("artifact")
        require(key and len(key) == 64 and all(c in "0123456789abcdef" for c in key), "no output")
        value = parse(bounded(Path(".axi/objects") / key, 1048576))
        require(digest(value) == key, "output mismatch")
        self.show(value)

    def inspect(self):
        path = filedialog.askopenfilename(filetypes=[("AXNODE", "*.axnode")])
        if path:
            self.show(Container(bounded(Path(path), MAX_SIZE)).entries)

    def compare(self):
        items = []
        for path in sorted(Path(".axi/runs").glob("*/summary.md")):
            summary = bounded(path, 1048576).decode()
            if summary.startswith(("# Paired diagnostics", "# Backend40 public diagnostics")):
                items.append(parse(summary.split("\n\n", 1)[1]))
        self.show(items)


def start():
    window = tk.Tk()
    Desk(window)
    window.mainloop()
