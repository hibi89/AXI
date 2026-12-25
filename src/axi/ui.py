"""Offline Windows workbench. Operator actions only, no web listener."""
import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from .__main__ import solve
from .node import Container, MAX_SIZE, bounded
from .registry import search
from .storage import execute, ledger, report, submit, transition
from .task import parse, require

INK = "#131b29"
PAPER = "#f3f5f7"
TEAL = "#00655b"


class Desk:
    def __init__(self, window):
        self.window = window
        window.title("AXI   /   Local Research")
        window.geometry("1050x670")
        window.minsize(760, 520)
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
        tk.Label(top, text="●   오프라인   ·   합성 데이터", fg="#82efcf", bg=INK).pack(side="right")
        self.status = tk.StringVar(value="작업 명세 JSON을 열어 검토한 후 실행하세요.")
        tk.Label(window, textvariable=self.status, anchor="w", bg=PAPER, fg=TEAL, padx=20,
                 pady=10).pack(side="bottom", fill="x")
        bar = tk.Frame(window, bg=PAPER, padx=16, pady=12)
        bar.pack(fill="x")
        self.buttons = {}
        for name, action in [("명세 열기", self.open_task), ("실행", self.run),
                             ("대기 보류", lambda: self.change("PAUSED")),
                             ("대기 복귀", lambda: self.change("QUEUED")),
                             ("취소", lambda: self.change("CANCELLED")),
                             ("결과", self.result), ("새로고침", self.refresh)]:
            button = ttk.Button(bar, text=name, command=lambda f=action: self.guard(f))
            button.pack(side="left", padx=3)
            self.buttons[name] = button
        split = ttk.Panedwindow(window, orient="horizontal")
        split.pack(fill="both", expand=True, padx=18)
        self.queue = ttk.Treeview(split, columns=("family", "state"), show="headings", selectmode="browse")
        self.queue.heading("family", text="작업")
        self.queue.heading("state", text="상태")
        self.queue.column("family", width=195)
        self.queue.column("state", width=118)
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
            self.status.set("완료   ·   실행 이력과 결과를 확인하세요.")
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
        transition(run, state)
        self.refresh(run)

    def run(self):
        run = self.selected()
        try:
            execute(run, solve)
        finally:
            self.refresh(run)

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
            if summary.startswith("# Paired diagnostics"):
                items.append(parse(summary.split("\n\n", 1)[1]))
        self.show(items)


def start():
    window = tk.Tk()
    Desk(window)
    window.mainloop()
