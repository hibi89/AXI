"""Offline Windows workbench. Operator actions only, no web listener."""
import json
from concurrent.futures import ThreadPoolExecutor
from argparse import Namespace
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk, messagebox, simpledialog

from .__main__ import solve, automatic
from .node import bounded, inspect_file
from .registry import search
from .storage import execute, ledger, report, submit, control, RestoreHold, workspace_authority
from .task import parse, require

INK = "#131b29"
PAPER = "#f3f5f7"
TEAL = "#00655b"




_model_wait = {
    "short_limit": "짧은 문맥의 입력 한도를 초과했습니다. 질문을 줄이거나 새 대화에서 설정을 바꾸세요.",
    "context_exceeded": "서버가 보고한 토큰 수가 요청 한도를 넘었습니다.",
    "model_busy": "다른 AXI 요청이 로컬 모델을 사용 중입니다. 끝난 뒤 다시 질문하세요.",
    "model_slot_unavailable": "모델 사용 여부를 확인할 수 없어 요청을 보류했습니다. 원문 조회는 가능합니다.",
}


class LocalChat:
    def __init__(self, desk):
        from tkinter.scrolledtext import ScrolledText
        self.desk = desk
        self.chat = self.pending = self.timer = self.stop_check = None
        win = self.win = tk.Toplevel(desk.window)
        win.title("AXI   /   로컬 대화")
        win.geometry("760x620")
        win.minsize(580, 460)
        win.bind("<Destroy>", self.destroyed)
        panel = ttk.Frame(win, padding=16)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="로컬 대화", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(panel, text="최근 문답 최대 8쌍을 이 PC의 Ollama로 보냅니다. AXI는 대화를 파일로 저장하지 않습니다.",
                  wraplength=530).pack(anchor="w", pady=6)
        self.loading = False
        self.candidates = []
        picker = ttk.Frame(panel)
        picker.pack(fill="x", pady=4)
        self.refresh = ttk.Button(picker, text="설치 목록 조회", command=self.discover)
        self.refresh.pack(side="left")
        self.kit = ttk.Button(picker, text="통합 점검", command=lambda: self.check(full=True))
        self.kit.pack(side="right", padx=(8, 0))
        self.choices = ttk.Combobox(picker, state="disabled")
        self.choices.pack(side="left", fill="x", expand=True, padx=(8, 0))
        self.choices.bind("<<ComboboxSelected>>", self.choose)
        header = ttk.Frame(panel)
        header.pack(fill="x", pady=5)
        ttk.Label(header, text="설치한 모델 ID").pack(side="left")
        self.model_id = tk.StringVar(master=win)
        self.model = ttk.Entry(header, textvariable=self.model_id)
        self.model_id.trace_add("write", self.edited)
        self.model.pack(side="left", fill="x", expand=True, padx=8)
        self.reset = ttk.Button(header, text="대화 지우기", command=self.clear)
        self.reset.pack(side="right")
        self.probe = ttk.Button(header, text="대화 점검", command=self.check)
        self.probe.pack(side="right", padx=5)
        self.short = tk.BooleanVar(master=win, value=False)
        self.short_option = ttk.Checkbutton(panel, variable=self.short,
            text="짧은 대화 요청 · 문맥 2048 요청, 입력 1536바이트 · 오래된 문답 생략")
        self.short_option.pack(anchor="w", pady=(0,4))
        self.status = tk.StringVar(value="외부 연결이 없는 로컬 모델인지 확인한 뒤 시작하세요.")
        ttk.Label(panel, textvariable=self.status, wraplength=530).pack(side="bottom", anchor="w", pady=4)
        row = ttk.Frame(panel)
        row.pack(side="bottom", fill="x", pady=(8, 0))
        self.send_button = ttk.Button(row, text="보내기", command=self.send)
        self.send_button.pack(side="right", padx=(6, 0))
        self.question = tk.Text(row, height=3, wrap="word", font=("Segoe UI", 11))
        self.question.pack(fill="x", expand=True)
        self.question.bind("<Control-Return>", self.send)
        self.out = ScrolledText(panel, wrap="word", state="disabled", font=("Segoe UI", 11), padx=12, pady=8)
        self.out.pack(fill="both", expand=True)
        self.out.tag_configure("speaker", foreground=TEAL, font=("Segoe UI", 10, "bold"))
        self.model.focus_set()

    def destroyed(self, event):
        if event.widget != self.win:
            return
        if self.stop_check is not None:
            self.stop_check.set()
        if self.timer is not None:
            self.win.after_cancel(self.timer)
            self.timer = None
        if self.chat:
            self.chat.clear(close=True)
        if self.pending:
            self.pending.cancel()

    def edited(self, *args):
        i = self.choices.current()
        if 0 <= i < len(self.candidates) and self.model.get() != self.candidates[i]["pin"]:
            self.choices.set("")
            self.status.set("입력란의 모델 ID를 사용합니다.")

    def picker_state(self):
        available = not self.pending and not self.chat
        self.short_option.configure(state="normal" if available else "disabled")
        self.kit.configure(state="disabled" if self.pending else "normal")
        self.refresh.configure(state="normal" if available else "disabled")
        self.choices.configure(state="readonly" if available and self.candidates else "disabled")

    def choose(self, event=None):
        index = self.choices.current()
        if not self.pending and not self.chat and 0 <= index < len(self.candidates):
            item = self.candidates[index]
            self.model_id.set(item["pin"])
            self.status.set("모델 확인값을 고정했습니다. 대화 점검으로 응답을 확인하세요.\nSHA-256 " + item["digest"])

    def discover(self):
        from .model import list_local_models
        if self.pending or self.chat:
            return
        if any(self.model.get() == row["pin"] for row in self.candidates):
            self.model.delete(0, "end")
        self.candidates = []
        self.choices.set("")
        self.choices.configure(values=())
        self.loading = True
        for widget in (self.send_button, self.reset, self.question, self.model, self.probe):
            widget.configure(state="disabled")
        self.status.set("이 PC의 Ollama에서 설치 목록을 확인합니다.")
        self.pending = self.desk.worker.submit(list_local_models)
        self.picker_state()
        self.timer = self.win.after(80, self.poll)

    def show_candidates(self, result):
        self.loading = False
        self.model.configure(state="normal")
        self.candidates = result["candidates"]
        self.choices.configure(values=[
            f"{x['name']}   ·   {x['size'] / 2**20:,.1f} MiB   ·   {x['quantization']}"
            for x in self.candidates])
        self.picker_state()
        if self.candidates:
            self.status.set(f"후보 {len(self.candidates)}개 · 제외 {result['excluded']}개 · 목록에서 선택하세요. "
                            "실제 응답과 메모리 적합성은 확인 전입니다.")
        else:
            reason = result["reason"]
            self.status.set({
                "unavailable": "이 PC의 Ollama에 연결할 수 없습니다. 실행 상태를 확인하세요.",
                "timeout": "설치 목록 조회 시간이 초과됐습니다.",
                "empty_inventory": "서버에 등록된 모델이 없습니다.",
                "no_local_candidates": "로컬 파일 정보를 확인할 수 있는 모델이 없습니다.",
                "inventory_too_large": "목록이 1 MiB를 초과했습니다.",
            }.get(reason, "목록을 확인할 수 없습니다. " + reason))

    def clear(self):
        if self.chat:
            self.chat.clear(close=True)
        self.chat = None
        self.picker_state()
        self.model.configure(state="normal")
        self.question.delete("1.0", "end")
        self.out.configure(state="normal")
        self.out.delete("1.0", "end")
        self.out.configure(state="disabled")
        self.status.set("새 대화입니다. 이전 문답은 다음 요청에 포함되지 않습니다.")

    def kit_result(self, data):
        env = data["runtime"]
        title = {"PROBES_PASS": "지정 시험 통과", "BASIC_ONLY": "기본 작업 통과 · 모델 미시험",
                 "HOLD": "점검 보류"}[data["status"]]
        basic = {"settlement": "정산", "conflict": "충돌 보류", "review": "코드 검토",
                 "lookup": "검색", "unrelated": "무관 질문 보류"}
        checks = " · ".join(label+" "+data["checks"].get(k, {}).get("status", "NOT_RUN")
                            for k, label in basic.items())
        lines = [title+" "+data.get("reason", ""), checks,
                 f"Python {env['python']} · SQLite {env['sqlite']} {env['database']} · 화면 {env['desktop']}"]
        if data["model_requested"]:
            rows = data["rows"]
            skipped = sum(r["status"] == "NOT_RUN" for r in rows.values())
            lines.append(f"일반 {rows['general']['status']} · 문서 {rows['document']['status']} · "
                         f"대조 {data['control']} · 대화 정답 {data['dialogue_correct']}/4")
            lines.append(f"생성 요청 {data['model_calls']}회 · 미실행 {skipped}개")
        lines.append("기기의 외부망 차단 여부는 별도 확인이 필요합니다.")
        self.status.set("\n".join(lines))

    def check(self, full=False):
        from threading import Event
        from .model import conversation_check, kit_check
        if self.stop_check is not None:
            self.stop_check.set()
            self.status.set("진행 중인 응답이 끝나면 다음 점검 요청을 보내지 않습니다.")
            return
        model = self.model.get().strip()
        if self.pending or (not model and not full):
            self.status.set("설치한 로컬 모델 ID를 입력하세요.")
            return
        title = "통합 점검" if full else "대화 점검"
        count = 7 if full else 5
        if model and not messagebox.askyesno(title, f"별도 세션에서 합성 질문을 최대 {count}회 로컬 Ollama에 보냅니다. "
                                             "현재 대화 내용은 사용하지 않습니다. 시작할까요?", parent=self.win, default="no"):
            return
        self.stop_check = Event()
        self.probe.configure(text="점검 중지")
        for w in (self.send_button, self.reset, self.question, self.model):
            w.configure(state="disabled")
        if full:
            self.status.set("실행 환경과 기본 작업을 확인합니다. 모델을 지정한 경우 답변과 문맥도 점검합니다.")
            self.pending = self.desk.worker.submit(kit_check, model, self.stop_check, desktop_open=True)
        else:
            self.status.set("문맥 없는 질문과 두 개의 독립 대화를 점검 중입니다.")
            self.pending = self.desk.worker.submit(conversation_check, model, self.stop_check)
        self.picker_state()
        self.timer = self.win.after(80, self.poll)

    def send(self, event=None):
        from .model import Conversation
        question = self.question.get("1.0", "end-1c").strip()
        model = self.model.get().strip()
        if self.pending or not model or not 0 < len(question) <= 2048:
            self.status.set("모델 ID와 1~2048자의 질문을 입력하세요.")
            return "break"
        if not self.chat:
            short = self.short.get()
            if not messagebox.askyesno("로컬 대화 시작",
                    "현재 질문과 이 창의 최근 문답을 로컬 Ollama에 보냅니다. 서버는 별도로 기록할 수 있습니다. "
                    + ("짧은 문맥으로 " if short else "") + "대화를 시작할까요?", parent=self.win, default="no"):
                return "break"
            if (self.short.get() != short or self.model.get().strip() != model or
                    self.question.get("1.0", "end-1c").strip() != question):
                self.status.set("입력이 바뀌었습니다. 다시 확인하세요.")
                return "break"
            self.chat = Conversation(model, short_context=True) if short else Conversation(model)
            self.model.configure(state="disabled")
        self.status.set("답변을 기다리고 있습니다.")
        for w in (self.send_button, self.reset, self.question, self.probe):
            w.configure(state="disabled")
        self.pending = self.desk.worker.submit(self.chat.send, question)
        self.picker_state()
        self.timer = self.win.after(80, self.poll)
        return "break"

    def poll(self):
        self.timer = None
        if not self.pending.done():
            self.timer = self.win.after(80, self.poll)
            return
        pending, self.pending = self.pending, None
        for w in (self.send_button, self.reset, self.question, self.probe):
            w.configure(state="normal")
        if self.loading:
            self.show_candidates(pending.result())
            return
        self.picker_state()
        if self.stop_check is not None:
            self.stop_check = None
            self.probe.configure(text="대화 점검")
            self.model.configure(state="disabled" if self.chat else "normal")
            data = pending.result()
            if data.get("protocol") == "kit-v1":
                self.kit_result(data)
                return
            rows = data["rows"]
            matched = sum(r.get("context_ok", False) for r in rows)
            skipped = sum(r["status"] == "NOT_RUN" for r in rows)
            title = "지정 문답 통과" if data["status"] == "PROBES_PASS" else "점검 보류"
            self.status.set(f"{title} · 대조 {data['control']} · 정답 {data['correct']}/4 · "
                            f"문맥 일치 {matched}/5 · 미실행 {skipped} · 요청 {data['model_calls']}회 "
                            + data.get("reason", ""))
            return
        result = pending.result()
        if result["status"] != "MODEL_DRAFT":
            self.status.set(_model_wait.get(result["reason"],
                            "보류 · " + result["reason"] + " · 실패한 문답은 제외했습니다. 모델을 바꾸려면 대화를 지우세요."))
            return
        question = self.question.get("1.0", "end-1c").strip()
        self.question.delete("1.0", "end")
        self.out.configure(state="normal")
        for name, text in (("나", question), ("AXI · 모델 초안", result["answer"])):
            self.out.insert("end", name+"\n", "speaker")
            self.out.insert("end", text+"\n\n", ())
        self.out.configure(state="disabled")
        self.out.see("end")
        self.status.set(f"이전 문답 {result['prior_pairs']}쌍 전달 · 오래된 문답 {result['omitted']}쌍 제외 · Ctrl+Enter 전송")
        self.question.focus_set()


class OfflineQuestions:
    def __init__(self, desk):
        self.desk = desk
        self.files = ()
        self.pending = None
        win = self.win = tk.Toplevel(desk.window)
        win.title("AXI   /   오프라인 질문")
        win.geometry("780x600")
        win.minsize(620, 450)
        box = ttk.Frame(win, padding=18)
        box.pack(fill="both", expand=True)
        ttk.Label(box, text="오프라인 질문", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(box, text="모델을 비우면 선택한 문서의 원문만 찾습니다. 질문 기록은 AXI에 저장하지 않습니다.").pack(anchor="w", pady=6)
        row = ttk.Frame(box)
        row.pack(fill="x")
        self.choose = ttk.Button(row, text="문서 선택", command=self.select)
        self.choose.pack(side="left")
        self.add = ttk.Button(row, text="문서 추가", command=lambda: self.select(append=True))
        self.add.pack(side="left", padx=(4,0))
        self.clear = ttk.Button(row, text="선택 해제", command=lambda: self.attach(()))
        self.clear.pack(side="left", padx=4)
        ttk.Label(row, text="로컬 Ollama 모델 ID").pack(side="left", padx=6)
        self.model = ttk.Entry(row)
        self.model.pack(side="left", expand=True, fill="x")
        self.names = tk.StringVar(value="선택한 문서 없음")
        ttk.Label(box, textvariable=self.names, wraplength=550).pack(anchor="w", pady=6)
        self.question = tk.Text(box, height=3, wrap="word", font=("Segoe UI", 11))
        self.question.pack(fill="x")
        self.question.focus_set()
        stock = ttk.Frame(box)
        stock.pack(fill="x", pady=(6,0))
        ttk.Label(stock, text="수량 합산 시에만   고유 번호 열").pack(side="left")
        self.key_col = ttk.Entry(stock, width=12)
        self.key_col.pack(side="left", padx=6)
        ttk.Label(stock, text="단위 열").pack(side="left")
        self.unit_col = ttk.Entry(stock, width=12)
        self.unit_col.pack(side="left", padx=6)
        proof = ttk.Frame(box)
        proof.pack(fill="x", pady=(8, 0))
        ttk.Label(proof, text="문서 확인값").pack(side="left")
        self.receipt = ttk.Entry(proof, font=("Consolas", 10))
        self.receipt.pack(side="left", fill="x", expand=True, padx=6)
        self.recheck = ttk.Button(proof, text="근거 재확인", command=self.verify_sources)
        self.recheck.pack(side="right")
        controls = ttk.Frame(box)
        self.ask = ttk.Button(controls, text="질문하기", command=self.send)
        controls.pack(fill="x", pady=8)
        self.check = ttk.Button(controls, text="단절 대비 점검", command=self.diagnose)
        self.check.pack(side="left")
        self.ask.pack(side="right")
        from tkinter.scrolledtext import ScrolledText
        self.out = ScrolledText(box, wrap="word", font=("Segoe UI", 11), state="disabled")
        self.out.pack(fill="both", expand=True)

    def attach(self, files):
        if len(files) > 8:
            self.show("문서는 최대 8개입니다. 이전 선택을 유지합니다.")
            return
        self.files = tuple(files)
        if not self.files:
            for field in (self.key_col, self.unit_col):
                field.delete(0,"end")
        labels = [f"문서 {n} · {Path(f).name}" for n, f in enumerate(self.files, 1)]
        self.names.set("   ".join(labels) or "선택한 문서 없음")
        if self.has_table():
            self.show("표 조회 예시   품목=손전등 & 창고=동쪽 -> 수량\n열 이름과 값을 정확히 입력하세요. 모델은 사용하지 않습니다.")
            return
        self.show("")

    def has_table(self):
        return any(Path(p).suffix.lower() in (".csv", ".tsv") for p in self.files)

    def select(self, append=False):
        paths = filedialog.askopenfilenames(parent=self.win, title="미리 준비한 로컬 문서 선택",
                                             filetypes=[("UTF-8", "*.txt *.md *.csv *.tsv")])
        if paths:
            self.attach(self.files + tuple(paths) if append else paths)

    def show(self, text):
        self.out.configure(state="normal")
        self.out.delete("1.0", "end")
        self.out.insert("end", text)
        self.out.configure(state="disabled")

    def stock_fields(self):
        values = self.key_col.get().strip(), self.unit_col.get().strip()
        if not any(values):
            return {}
        return dict(total_by=values[0], unit_column=values[1])

    def send(self):
        from .model import offline_ask
        question = self.question.get("1.0", "end-1c").strip()
        model = self.model.get().strip()
        if not question or len(question) > 2048 or len(self.files) > 8:
            self.show("질문은 1~2048자, 문서는 최대 8개입니다.")
            return
        if self.has_table() or self.stock_fields():
            model = ""
        if model and not messagebox.askyesno("이 PC의 모델 사용",
                "질문과 일치하는 발췌를 이 PC의 Ollama에 보냅니다. 로컬 전용 설정을 확인했나요?",
                parent=self.win, default="no"):
            return
        self.start(offline_ask, question, self.files, model, **self.stock_fields())

    def verify_sources(self):
        from .model import offline_ask
        question = self.question.get("1.0", "end-1c").strip()
        proof = self.receipt.get().strip()
        if not question or len(question) > 2048 or len(self.files) > 8:
            self.show("질문은 1~2048자, 문서는 최대 8개입니다.")
            return
        self.start(offline_ask, question, self.files, recheck=proof, **self.stock_fields())

    def diagnose(self):
        from .model import offline_check
        model = self.model.get().strip()
        if model and not messagebox.askyesno("로컬 생성 점검",
                "합성 질문 두 개를 이 PC의 Ollama에 보냅니다. 선택한 문서와 작성 중인 질문은 사용하지 않습니다. "
                "모델이 로컬 전용인지 확인했나요?", parent=self.win, default="no"):
            return
        self.start(offline_check, model)

    def start(self, operation, *args, **kwargs):
        self.show("처리 중…")
        for w in (self.ask, self.check, self.choose, self.add, self.clear, self.question, self.model,
                  self.receipt, self.recheck, self.key_col, self.unit_col):
            w.configure(state="disabled")
        self.pending = self.desk.worker.submit(operation, *args, **kwargs)
        self.win.after(80, self.poll)

    def poll(self):
        if not self.pending.done():
            self.win.after(80, self.poll)
            return
        for w in (self.ask, self.check, self.choose, self.add, self.clear, self.question, self.model,
                  self.receipt, self.recheck, self.key_col, self.unit_col):
            w.configure(state="normal")
        try:
            data = self.pending.result()
        except (OSError, ValueError, UnicodeError):
            self.show("입력을 확인하세요. UTF-8 TXT, MD, CSV, TSV 문서는 파일당 최대 512 KiB입니다.")
            return
        if "checks" in data:
            labels = {"settlement": "정산", "conflict": "금액 충돌 보류", "review": "코드 검토",
                      "lookup": "한국어 자료 검색", "unrelated": "무관한 질문 보류",
                      "general": "한국어 계산 답변", "document": "문서 답변과 출처"}
            lines = ["기본 작업 통과" if data["basic"] else "기본 작업 점검 필요"]
            for key, row in {**data["checks"], **data["generation"]}.items():
                lines.append(f"{labels[key]}  ·  {row['status']}  ·  {row['ns']/1e6:.1f} ms")
            lines.append({"NOT_RUN": "모델 미시험 · 설치된 로컬 모델 ID를 입력해 점검하세요.",
                          "PASS": "지정 답변 2건 통과",
                          "HOLD": "모델 점검 보류 · " + data.get("reason", "입력 확인")}[data["model"]])
            lines.append("이 점검으로 기기의 외부망 차단 여부는 확인할 수 없습니다.")
            self.show("\n".join(lines))
            return
        hints = {**_model_wait,
                 "stock_columns": "합산하려면 같은 구조의 표에서 고유 번호·단위·수량을 서로 다른 열로 지정하세요. 일반 조회는 두 칸을 비우세요.",
                 "stock_identity": "빈 번호나 양끝에 공백이 있는 번호가 있습니다.",
                 "stock_changed": "같은 번호의 행 내용이 다릅니다. 사본과 원본을 대조하세요.",
                 "stock_unit": "일치한 행의 단위가 비었거나 서로 다릅니다. 단위 조건을 추가하세요.",
                 "stock_quantity": "수량은 0 또는 0으로 시작하지 않는 12자리 이내 정수여야 합니다.",
                 "stock_limit": "고유 번호가 2만 개를 넘었습니다.",
                 "mixed_sources": "표와 일반 문서를 따로 선택하세요.",
                 "table_query": "표 질문 예시   품목=손전등 & 창고=동쪽 -> 수량",
                 "table_columns": "모든 표에 필요한 열이 있는지 확인하세요.",
                 "table_format": "표 형식 오류 · UTF-8, 고유한 열 이름, 각 행의 열 수와 길이를 확인하세요.",
                 "inputs_changed": "질문, 파일 내용 또는 순서가 달라졌습니다. 새 조회는 질문하기를 누르세요.",
                 "invalid_receipt": "이전 문서 확인값 64자를 붙여 넣으세요.",
                 "documents_required": "재확인할 문서를 이전 순서대로 선택하세요.",
                 "documents_unavailable": "파일을 읽지 못했습니다. 문서 위치와 크기를 확인하세요.",
                 "conflicting_values": "서로 다른 값이 있습니다. 원문을 대조하세요.",
                 "key_not_found": "조건이 일치하는 항목이 없습니다. 번호와 항목 이름을 확인하세요.",
                 "invalid_record": "일치 항목이 비어 있거나 한 줄에 표시할 수 없습니다.",
                 "truncated_response": "로컬 모델의 응답 전송이 끊겨 답변을 보류했습니다.",
                 "mixed_document": "일반 문장과 항목이 섞여 있어 일치한 원문만 표시합니다.",
                 "no_matching_text": "일치하는 원문이 없습니다. 검색어를 바꿔 보세요.",
                 "local_model_or_text_required": "문서를 선택하거나 설치한 로컬 모델 ID를 입력하세요."}
        lines = []
        if data.get("input_receipt"):
            self.receipt.delete(0, "end")
            self.receipt.insert(0, data["input_receipt"])
            if data["rechecked"]:
                lines.append("질문과 문서 내용 일치 · 모델 호출 없이 다시 조회했습니다.")
            else:
                lines.append("다음 조회 전에 확인값을 별도로 보관하세요. 답변의 진위를 보증하지 않습니다.")
        if data.get("reason"):
            lines.append(hints.get(data["reason"], "모델 답변 보류 · " + data["reason"]))
        if data.get("matches"):
            lines.append(f"일치한 행 {data['matches']}개 · 서로 다른 값마다 첫 행 표시")
        if data.get("more_values"):
            lines.append("서로 다른 값 중 처음 5개만 표시합니다.")
        if data["status"] == "LOCAL_TOTAL":
            lines.extend([f"합계  {data['total']} {data['unit']}  ·  모델 호출 없음",
                          f"고유 행 {data['unique']}개 · 중복 제외 {data['duplicates']}개 · 처음 5건까지 원문 표시"])
        elif data["status"] == "LOCAL_VALUE":
            lines.extend(["문서에 적힌 값 · 모델 호출 없음", data["answer"]])
        elif data.get("answer"):
            lines.extend(["모델 초안 · 내용을 직접 확인하세요.", data["answer"]])
            if data["sources"]:
                lines.append("모델이 참조한 번호  " + ", ".join(map(str, data["sources"])))
        if data["excerpts"]:
            lines.append("관련 원문")
        for ref in data["excerpts"]:
            label = f"문서 {ref['document']} · " if "document" in ref else ""
            if "header" in ref:
                lines.append("열 이름   " + ref["header"])
            lines.append(f"[{ref['id']}] {label}{ref['file']} · {ref['line']}행 {ref['column']}열\n{ref['text']}")
        self.show("\n\n".join(lines))


def resource_caption(values):
    def pair(key):
        item = values[key]
        if item["status"] != "MEASURED":
            return "미측정"
        def gib(n):
            if 0 < n < (1 << 30)/100:
                return "<0.01"
            return f"{n/(1 << 30):.2f}"
        return gib(item["available_bytes"])+" / "+gib(item["total_bytes"])
    return ("가용 / 전체 (GiB)    RAM  " + pair("host_ram") + "     작업 디스크  " +
            pair("workspace_disk") + "     VRAM  " + pair("vram") + "    ·    새로고침 시 갱신")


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
        self.questions = ttk.Button(top, text="오프라인 질문", command=lambda: OfflineQuestions(self))
        self.questions.pack(side="left", padx=16)
        self.chat_button = ttk.Button(top, text="로컬 대화", command=lambda: LocalChat(self))
        self.chat_button.pack(side="left")
        self.gpu_job = None
        self.gpu_epoch = 0
        self.resources = tk.StringVar()
        tk.Label(window, textvariable=self.resources, bg="#e1e8eb", fg=INK, anchor="w",
                 padx=20, pady=5).pack(fill="x")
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
                             ("결과", self.result), ("표 저장", self.export_table), ("새로고침", self.refresh)]:
            button = ttk.Button(bar, text=name, command=lambda f=action: self.guard(f))
            button.pack(side="left", padx=3)
            self.buttons[name] = button
        options = tk.Frame(window, bg=PAPER, padx=18, pady=4)
        options.pack(fill="x")
        self.auto = tk.BooleanVar(value=True)
        ttk.Checkbutton(options, text="자동 선택", variable=self.auto).pack(side="left")
        tk.Label(options, text="모델 ID · 비우면 호출 없음", bg=PAPER).pack(side="left")
        self.model = ttk.Entry(options, width=22)
        self.model.pack(side="left", padx=8)
        for name, action in [("노드 실행", self.node_run), ("노드 복구", lambda: self.node_run(True)),
                             ("계산식 실행", self.manual_run), ("저장소 검수", self.audit)]:
            self.buttons[name] = ttk.Button(options, text=name, command=lambda f=action: self.guard(f))
            self.buttons[name].pack(side="left", padx=3)
        split = ttk.Panedwindow(window, orient="horizontal")
        split.pack(fill="both", expand=True, padx=18)
        pane = ttk.Frame(split)
        nav = ttk.Frame(pane, padding=(0, 4))
        nav.pack(side="bottom", fill="x")
        self.newer = ttk.Button(nav, text="이전", command=lambda: self.guard(lambda: self.turn(-1)))
        self.older = ttk.Button(nav, text="다음", command=lambda: self.guard(lambda: self.turn(1)))
        self.newer.pack(side="left")
        self.older.pack(side="right")
        self.page_label = ttk.Label(nav, anchor="center")
        self.page_label.pack(fill="x", expand=True)
        self.queue = ttk.Treeview(pane, columns=("family", "state"), show="headings", selectmode="browse")
        self.queue.heading("family", text="작업")
        self.queue.heading("state", text="상태")
        self.queue.column("family", width=195)
        self.queue.column("state", width=165)
        self.queue.bind("<<TreeviewSelect>>", lambda _: self.guard(self.detail) if self.queue.selection() else None)
        scroll = ttk.Scrollbar(pane, orient="vertical", command=self.queue.yview)
        scroll.pack(side="right", fill="y")
        self.queue.configure(yscrollcommand=scroll.set)
        self.queue.pack(fill="both", expand=True)
        split.add(pane, weight=2)
        self.view = tk.Text(split, bg="white", fg=INK, padx=18, pady=14, wrap="word",
                            font=("Consolas", 11), borderwidth=0, state="disabled")
        split.add(self.view, weight=3)
        tools = tk.Frame(window, bg=PAPER, padx=18, pady=8)
        tools.pack(fill="x")
        self.term = ttk.Entry(tools)
        self.term.pack(side="left", padx=4)
        for name, action in [("경험 관리", self.experiences), ("초안 추출", self.extract),
                             ("노드 검사", self.inspect), ("실험 비교", self.compare), ("기록 내보내기", self.export_run)]:
            self.buttons[name] = ttk.Button(tools, text=name, command=lambda f=action: self.guard(f))
            self.buttons[name].pack(side="left", padx=3)
        bar_menu = tk.Menu(window)
        self.research_base = None
        self.transfer_menu = tk.Menu(bar_menu, tearoff=False)
        for label, method in [("권한 확인값 표시", self.authority), ("사본 복원 승인", self.restore),
                              ("구버전 원본 등록", self.enroll), ("백업 만들기", self.backup),
                              ("백업 대조", self.verify_backup),
                              ("백업 복사", self.copy_backup),
                              ("AXNODE 승인 대조", self.node_preflight),
                              ("연구 근거 재검토", self.review_research),
                              ("연구 비교 기준 지정", self.pin_research),
                              ("선택한 연구와 비교", self.compare_research),
                              ("두 백업 비교", self.compare_backups),
                              ("규칙 가르치기", self.teach),
                              ("GPU 메모리 점검", self.check_gpu),
                              ("정산 AXNODE 후보 비교", self.preview_nodes)]:
            self.transfer_menu.add_command(label=label, command=lambda fn=method: self.guard(fn))
        bar_menu.add_cascade(label="작업공간", menu=self.transfer_menu)
        self.review_menu = tk.Menu(bar_menu, tearoff=False)
        self.review_menu.add_command(label="정답 파일로 결과 확인", command=lambda: self.guard(self.confirm))
        self.review_menu.add_command(label="결과 재사용 철회", command=lambda: self.guard(self.withdraw_result))
        self.review_menu.add_command(label="오답 대조 및 격리", command=lambda: self.guard(self.counterexample))
        bar_menu.add_cascade(label="결과 재사용", menu=self.review_menu)
        self.pipeline_menu = tk.Menu(bar_menu, tearoff=False)
        self.pipeline_menu.add_command(label="연결 명세 준비", command=lambda: self.guard(self.prepare))
        self.pipeline_menu.add_command(label="활성 버전으로 새 사본 준비",
                                       command=lambda: self.guard(lambda: self.prepare(True)))
        self.pipeline_menu.add_command(label="중단된 연결 작업 복구", command=lambda: self.guard(self.recover_pipeline))
        bar_menu.add_cascade(label="계산식 연결", menu=self.pipeline_menu)
        bar_menu.add_command(label="업무 이벤트 추가", command=lambda: self.guard(self.follow_workflow))
        bar_menu.add_command(label="Python 검토", command=lambda: self.guard(self.queue_review))
        bar_menu.add_command(label="실행 현황", command=lambda: self.guard(self.activity))
        bar_menu.add_command(label="보류 재확인", command=lambda: self.guard(self.retry_held))
        bar_menu.add_command(label="Python 흐름 검토",
                             command=lambda: self.guard(lambda: self.queue_review(flow=True)))
        window.configure(menu=bar_menu)
        self.guard(self.refresh)

    def confirm(self):
        from .transform import review_result
        run = self.selected()
        name = filedialog.askopenfilename(parent=self.window, title="별도로 검증한 정답 JSON 선택",
                                          filetypes=[("JSON", "*.json")])
        if not name:
            return
        expected = parse(bounded(Path(name), 1048576))
        through = simpledialog.askstring("결과 확인", "재사용 만료일 (UTC, YYYY-MM-DD)", parent=self.window)
        if through and messagebox.askyesno("결과 재사용 승인",
                f"선택한 정답과 일치하면 {through}까지 동일한 요청에 이 결과를 재사용할까요?",
                parent=self.window, default="no"):
            self.show(review_result(run, expected, through.strip()))
            self.status.set("결과 확인 완료   ·   백업용 권한 확인값을 갱신하세요.")

    def counterexample(self):
        from .transform import counterexample
        run = self.selected()
        filename = filedialog.askopenfilename(parent=self.window, title="독립적으로 확인한 정답 JSON 선택",
                                             filetypes=[("JSON", "*.json")])
        if not filename:
            return
        expected = parse(bounded(Path(filename), 65536))
        result = counterexample(run, expected)
        self.show(result)
        if result["status"] == "MATCH":
            self.status.set("정답과 일치 · 승인 상태 유지")
            return
        if result["status"] != "MISMATCH":
            self.status.set("대조 보류 · 현재 승인 버전에서 계산한 결과와 원본을 확인하세요.")
            return
        if not messagebox.askyesno("오답 격리 승인",
                f"작업 {run[:8]} · 버전 {result['version']}의 결과가 정답과 다릅니다.\n"
                "정답을 별도로 검증했나요? 이 버전을 격리하고 이후 검증에 이 사례를 필수로 등록합니다. "
                "정답 파일과 실행 ID를 따로 보관하세요.", parent=self.window, default="no"):
            self.status.set("격리 취소 · 승인 상태 유지")
            return
        self.show(counterexample(run, expected, approve=result["evidence"]))
        self.status.set("격리 완료 · 원본 ID와 정답을 보관하고 백업을 갱신하세요.")

    def withdraw_result(self):
        from .transform import review_result
        run = self.selected()
        if messagebox.askyesno("결과 재사용 철회", "선택한 원본 실행의 결과 재사용을 중단할까요?",
                               parent=self.window, default="no"):
            self.show(review_result(run, withdraw=True))
            self.status.set("결과 재사용 철회 완료   ·   계산식 승인은 유지됩니다.")

    def backup(self):
        from .storage import snapshot_create
        require(self.pending is None, "active worker")
        if messagebox.askyesno("백업 만들기", "다른 실행을 종료했나요? 작업공간 전체를 현재 폴더에 복사합니다. "
                               "백업은 암호화되지 않습니다.", parent=self.window, default="no"):
            result = snapshot_create()
            self.show(result)
            self.status.set("백업 완료 · evidence와 authority를 백업 외부에 따로 보관하세요.")

    def compare_backups(self):
        from .storage import snapshot_compare
        if self.pending is not None:
            self.status.set("진행 중인 작업이 끝난 뒤 비교하세요.")
            return
        self._research_view("원본과 복귀본을 순서대로 선택하세요. 두 백업을 변경하지 않습니다.")
        self.status.set("두 백업의 확인값을 각각 준비하세요.")
        left = backup_inputs(self.window, "원본")
        right = backup_inputs(self.window, "복귀본") if left else None
        if not right:
            self._research_view("비교를 취소했습니다.")
            self.status.set("비교 취소")
            return
        require(self.pending is None, "active worker")
        self._research_view("두 백업을 검사하고 있습니다. 저장장치를 분리하지 마세요.")
        self.status.set("백업 비교 중")
        self.pending = self.worker.submit(_compare_distinct, snapshot_compare, left, right)
        self.window.after(100, self.backup_comparison_poll)

    def backup_comparison_poll(self):
        if not self.pending.done():
            self.window.after(100, self.backup_comparison_poll)
            return
        handle, self.pending = self.pending, None

        def finish():
            self._research_view("비교 보류\n두 백업을 그대로 보존하고 아래 상태를 확인하세요.")
            result = handle.result()
            title, body = _backup_summary(result)
            self._research_view(body)
            self.status.set(title)
        self.guard(finish)

    def copy_backup(self):
        from .storage import snapshot_copy
        require(self.pending is None, "active worker")
        args = backup_inputs(self.window)
        if not args:
            return
        folder, proof, authority = args
        dest = filedialog.askdirectory(parent=self.window, title="새 백업을 만들 로컬 폴더 선택", mustexist=True)
        if not dest or not messagebox.askyesno("백업 복사 승인",
                f"원본  {folder}\n대상  {dest}\n\n암호화되지 않은 새 사본을 만듭니다. "
                "합성 시험 자료이고 최신 확인값을 따로 보관했나요?",
                parent=self.window, default="no"):
            return
        require(self.pending is None, "active worker")
        self.status.set("백업 복사와 대조 중입니다. 저장장치를 분리하지 마세요.")
        self.pending = self.worker.submit(snapshot_copy, folder, Path(dest), proof, authority)
        self.window.after(150, self.copy_poll)

    def copy_poll(self):
        if not self.pending.done():
            self.window.after(150, self.copy_poll)
            return
        handle, self.pending = self.pending, None
        def finish():
            result = handle.result()
            self.show(result)
            self.status.set("복사와 대조 완료 · " + result["folder"])
        self.guard(finish)

    def preview_nodes(self):
        """Read-only comparison across folders, including identically named files."""
        from .preview import plan
        require(self.pending is None, "active worker")
        spec = filedialog.askopenfilename(parent=self.window, title="실행 전 정산 명세 선택",
                                          filetypes=[("JSON", "*.json")])
        if not spec:
            return
        task = parse(bounded(Path(spec), 65536))
        paths = []
        while len(paths) < 16:
            file = filedialog.askopenfilename(parent=self.window, title="비교할 AXNODE 선택",
                                              filetypes=[("AXNODE", "*.axnode")])
            if not file:
                return
            paths.append(Path(file))
            if len(paths) == 16 or not messagebox.askyesno(
                    "후보 비교", "다른 파일도 함께 비교할까요?", parent=self.window):
                break
        choice = plan(task, paths)
        self.show(choice)
        if choice["decision"] == "READY":
            ref = choice["selected"]
            self.status.set(f"후보 {ref['index']+1} · {ref['node']} v{ref['version']} · 실행 전 재확인 필요")
        else:
            why = choice["reason"]
            self.status.set({
                "identity_required": "전표 번호가 회사 전체에서 유일한가요, 거래처 안에서만 유일한가요?",
                "ambiguous_selection": "여러 후보가 맞습니다. 사용할 파일 하나를 지정하세요.",
                "settlement_identity_mismatch": "전표 구분 기준이 다릅니다. 명세와 판본을 확인하세요.",
                "write_grant_missing": "사본 쓰기 권한이 없습니다.",
                "inactive_version": "더 이상 활성 상태인 판본이 아닙니다.",
                "invalid_envelope": "파일을 읽거나 검증할 수 없습니다.",
            }.get(why, "실행하지 않음 · " + why))

    def node_preflight(self):
        from .node import preflight
        require(self.pending is None, "active worker")
        path = filedialog.askopenfilename(parent=self.window, title="실행 없이 AXNODE 승인 대조",
                                          filetypes=[("AXNODE", "*.axnode")])
        if not path:
            return
        result = preflight(Path(path))
        self.show(result)
        if result["status"] == "MATCH":
            self.status.set(f"현재 승인 버전 {result['version']}과 일치 · 실제 실행 시 다시 확인합니다.")
        else:
            reason = result["reason"]
            self.status.set("대조 보류 · " + {
                "missing_metadata": "같은 이름 뒤에 .axi.json이 붙은 파일이 필요합니다.",
                "invalid_envelope": "노드 파일을 읽거나 검증하지 못했습니다.",
                "inactive_version": "활성 승인 버전이 아닙니다.",
                "missing_version": "현재 작업공간에 해당 버전이 없습니다.",
                "missing_registry": "현재 작업공간에 등록한 노드가 없습니다.",
                "workspace_moved": "이동한 작업공간의 복원 승인이 필요합니다.",
                "envelope_mismatch": "노드와 동반 파일이 일치하지 않습니다.",
                "package_mismatch": "승인된 내용과 일치하지 않습니다.",
                "approval_unavailable": "승인 기록을 확인할 수 없습니다.",
            }.get(reason, reason))

    def verify_backup(self):
        require(self.pending is None, "active worker")
        result = backup_dialog(self.window)
        if result:
            self.show(result)
            self.status.set("백업 대조 완료 · 파일 목록과 확인값이 일치합니다.")

    def authority(self):
        require(self.pending is None, "active worker")
        self.show(workspace_authority())
        self.status.set("최신 확인값을 백업과 별도로 보관하세요. 권한 변경 후에는 새 값을 확인하세요.")

    def restore(self):
        require(self.pending is None, "active worker")
        value = simpledialog.askstring("사본 복원", "신뢰하는 원본에서 별도로 보관한 최신 권한 확인값을 입력하세요.",
                                       parent=self.window)
        if value and messagebox.askyesno("사본 복원 승인",
                "파일 해시와 최신 승인·철회 내역을 확인했나요? 이 위치에서 작업을 허용합니다.",
                parent=self.window, default="no"):
            result = workspace_authority(expected=value.strip())
            self.refresh()
            self.show(result)
            self.status.set("복원 완료   ·   새 확인값을 별도로 보관하세요.")

    def enroll(self):
        require(self.pending is None, "active worker")
        if messagebox.askyesno("구버전 원본 등록",
                "현재 폴더가 신뢰하는 구버전 원본이고 권한이 최신인가요? 백업 사본에서는 등록하지 마세요.",
                parent=self.window, default="no"):
            result = workspace_authority(enroll=True)
            self.refresh()
            self.show(result)
            self.status.set("원본 등록 완료   ·   확인값을 별도로 보관하세요.")

    def guard(self, action):
        try:
            action()
        except RestoreHold as exc:
            reasons = {"same_backup": "같은 폴더를 두 번 선택했습니다. 서로 다른 두 백업을 선택하세요.",
                       "unrelated_workspaces": "서로 다른 작업공간에서 시작한 백업입니다. 출처를 확인하세요.",
                       "legacy_enrollment_required": "작업공간 메뉴에서 신뢰하는 구버전 원본만 등록하세요.",
                       "workspace_moved": "작업공간 메뉴에서 최신 확인값으로 사본 복원을 승인하세요.",
                       "authority_mismatch": "권한이 일치하지 않습니다. 최신 원본과 철회 내역을 확인하세요.",
                       "snapshot_inventory_changed": "백업 목록이 보관한 확인값과 다릅니다.",
                       "snapshot_contents_changed": "백업 파일이 누락되거나 변경되었습니다.",
                       "insufficient_space": "대상에 여유 공간이 부족합니다.",
                       "unsafe_transfer_path": "작업공간과 원본 백업 밖의 로컬 폴더를 선택하세요.",
                       "destination_inside_backup": "기존 백업 밖의 폴더를 선택하세요.",
                       "incomplete_transfer": "복사가 끝나지 않은 폴더입니다. 원본에서 새로 복사하세요.",
                       "destination_exists": "같은 이름의 대상이 있어 중지했습니다. 새로 시도하세요.",
                       "transfer_contents_changed": "복사 중 파일이 바뀌었습니다. 원본을 먼저 확인하세요.",
                       "already_bound": "이미 승인된 작업공간입니다.",
                       "already_enrolled": "이미 등록된 원장입니다. 사본은 복원 승인이 필요합니다."}
            self.status.set("보류   ·   " + reasons.get(str(exc), "작업공간 확인이 필요합니다."))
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

    def check_gpu(self):
        from .diagnostic import gpu_observation,resource_snapshot
        if self.gpu_job is not None or self.pending is not None:
            self.status.set("진행 중인 점검이나 작업이 끝난 뒤 다시 시도하세요.")
            return
        self.resources.set(resource_caption(resource_snapshot()))
        self.status.set("GPU 메모리 점검 중 · 최대 5초")
        self.gpu_job = self.worker.submit(gpu_observation)
        self.window.after(50,self._gpu_done,self.gpu_epoch)

    def _gpu_done(self,epoch):
        from .diagnostic import gpu_resources,resource_snapshot
        job = self.gpu_job
        if not job.done():
            self.window.after(50,self._gpu_done,epoch)
            return
        self.gpu_job = None
        if epoch != self.gpu_epoch:
            return
        try:
            observation = job.result()
        except Exception:
            observation = dict(status="UNMEASURED",devices=[],reason="query_failed")
        self.resources.set(resource_caption(gpu_resources(resource_snapshot(),observation)))
        devices = observation["devices"]
        if not devices:
            reason = {"tool_missing":"점검 도구 없음","timeout":"응답 시간 초과",
                      "invalid_output":"측정값 확인 필요"}.get(observation["reason"],"조회 실패")
            self.status.set("VRAM 미측정 · "+reason)
            return
        self.status.set(f"GPU {len(devices)}대 측정 · 방금 조회한 값입니다.")
        lines = ["여유 / 사용 / 전체 (MiB) · 모델 배치 여부는 미확인"]
        for n,dev in enumerate(devices,1):
            lines.append(f"{n}. {dev['name']}   ·   {dev['driver']}\n"
                         f"{dev['free_mib']} / {dev['used_mib']} / {dev['total_mib']}")
        if len(devices)>1:
            lines.append("여러 장치의 메모리는 합산하지 않습니다.")
        messagebox.showinfo("GPU 메모리", "\n\n".join(lines),parent=self.window)

    def refresh(self, select=None):
        from .diagnostic import resource_snapshot
        self.gpu_epoch = getattr(self,"gpu_epoch",0)+1
        if getattr(self,"gpu_job",None) is not None:
            self.status.set("새로고침 · 이전 GPU 점검은 표시하지 않습니다.")
        self.resources.set(resource_caption(resource_snapshot()))
        self.pages = [None]
        self.snapshot = None
        self.load_page(select)

    def turn(self, direction):
        if direction > 0 and self.after_page is not None:
            self.pages.append(self.after_page)
        elif direction < 0 and len(self.pages) > 1:
            self.pages.pop()
        else:
            return
        self.load_page()

    def load_page(self, select=None):
        from .storage import queue_page
        with ledger() as db:
            result = queue_page(db, self.pages[-1], self.snapshot)
            rows = result["items"]
            if select and not any(x["run_id"] == select for x in rows):
                task = db.execute("SELECT spec FROM tasks WHERE id=?", (select,)).fetchone()
                state = db.execute("SELECT state FROM receipts WHERE id=? ORDER BY seq DESC LIMIT 1",
                                   (select,)).fetchone()
                if task and state:
                    rows.insert(0, dict(run_id=select, family=parse(task[0])["family"], state=state[0]))
        self.snapshot, self.after_page = result["snapshot"], result["next_before"]
        self.newer.state(["!disabled" if len(self.pages)>1 else "disabled"])
        self.older.state(["!disabled" if self.after_page is not None else "disabled"])
        self.page_label.configure(text=f"{len(self.pages)}쪽 · 새로고침 시 갱신")
        self.queue.delete(*self.queue.get_children())
        for item in rows:
            self.queue.insert("", "end", iid=item["run_id"], values=(item["family"], item["state"]))
        self.queue.yview_moveto(0)
        if select and self.queue.exists(select):
            self.queue.selection_set(select)
            self.detail()
        else:
            self.show({})

    def detail(self):
        run = self.selected()
        with ledger() as db:
            task = parse(db.execute("SELECT spec FROM tasks WHERE id=?", (run,)).fetchone()[0])
        self.show({"contract": task, "trace": report(run)})

    def manual_run(self):
        run = self.selected()
        filename = filedialog.askopenfilename(filetypes=[("JSON expression", "*.json")])
        if not filename:
            return
        program = parse(bounded(Path(filename), 8192))
        require(type(program) is dict and set(program) == {"expression"}, "program format")
        self.show(program)
        if messagebox.askokcancel("계산식 실행", "이 식으로 선택한 합성 작업을 실행할까요?\n\n"
                                  + str(program["expression"])[:500]):
            self.launch(run, lambda: execute(run, lambda task: solve(task, supplied=program)))

    def extract(self):
        from .registry import extract
        body = extract(self.selected())
        self.term.delete(0, "end")
        self.term.insert(0, body["node"])
        self.show(body)
        self.status.set("초안 저장   ·   경험 관리에서 검증한 뒤 승격할 수 있습니다.")

    def teach(self):
        require(self.pending is None, "active worker")
        path = filedialog.askopenfilename(parent=self.window, title="계산 규칙을 가르칠 합성 명세 선택",
                                           filetypes=[("TaskSpec", "*.json")])
        if path:
            try:
                self.lesson = RuleLesson(self, path)
            except (KeyError, TypeError, ValueError, OSError, RecursionError):
                self.status.set("명세를 확인하세요. 정수 목록 하나와 정수 한 개를 받는 합성 변환이 필요합니다.")

    def experiences(self):
        self.manager = ExperienceManager(self)

    def recover_pipeline(self):
        from .graph import resume_pipeline
        run = self.selected()
        self.launch(run, lambda: resume_pipeline(run))

    def prepare(self, refresh=False):
        from .graph import prepare_pipeline
        from .task import digest
        path = filedialog.askopenfilename(parent=self.window, filetypes=[("Pipeline", "*.json")])
        if not path:
            return
        result = prepare_pipeline(Path(path), refresh)
        self.show(result)
        self.status.set("연결 명세 저장 · " + result["file"])
        labels = [f"{s['step']}   {s['previous'] or '–'} → {s['version']}" for s in result["steps"]]
        if messagebox.askyesno("계산식 연결", "\n".join(labels) + "\n\n새 작업을 대기열에 추가할까요?",
                               parent=self.window):
            spec = parse(bounded(Path(result["file"]), 65536))
            if digest(spec) != result["sha256"]:
                raise ValueError("prepared pipeline changed")
            self.refresh(submit(spec))

    def follow_workflow(self):
        from .storage import append_workflow
        parent = self.selected()
        path = filedialog.askopenfilename(parent=self.window, title="완료된 업무에 추가할 이벤트 선택",
                                          filetypes=[("JSON", "*.json")])
        if not path:
            return
        try:
            result = append_workflow(parent, parse(bounded(Path(path), 65536)))
        except ValueError:
            self.status.set("접수 보류 · 완료된 업무, 원본 결과, 파일 크기와 이벤트 순서를 확인하세요.")
            return
        self.refresh(result["run_id"])
        self.show(result)
        self.status.set({"QUEUED": "후속 업무 접수 · 선택한 작업을 실행하세요.",
                         "EXISTING": "같은 묶음이 이미 접수됐습니다.",
                         "UNCHANGED": "이미 반영된 이벤트입니다.",
                         "CONFLICT": "다른 후속 작업이 있습니다. 선택된 작업과 상태를 확인하세요."}[result["status"]])

    def queue_review(self, *, flow=False):
        from .domains import submit_review
        path = filedialog.askopenfilename(parent=self.window, title="합성 Python 예제 선택",
                                          filetypes=[("Python", "*.py")])
        if path and messagebox.askyesno("Python 정적 검토",
                "입력 원문이 작업 기록과 백업에 남습니다. 비밀 정보 없는 합성 예제인가요?",
                parent=self.window, default="no"):
            self.refresh(submit_review(Path(path), flow=flow))
            self.status.set("검토 접수 · 실행 후 표 저장으로 검토 내용을 확인하세요.")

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
        for label in ("실행", "노드 실행", "노드 복구", "계산식 실행"):
            self.buttons[label].state(["disabled"])
        self.status.set("실행 시작   ·   " + run[:8])
        self.window.after(50, self.poll)

    def run(self):
        from .model import Ollama
        run = self.selected()
        name = self.model.get().strip()
        if self.auto.get():
            self.launch(run, lambda: automatic(run, name))
            return
        model = Ollama(name) if name else None
        def selected_solver(task):
            if task["family"] == "backend.pipeline":
                return solve(task, model, run_id=run)
            return solve(task, model)
        self.launch(run, lambda: execute(run, selected_solver, model))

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
        for label in ("실행", "노드 실행", "노드 복구", "계산식 실행"):
            self.buttons[label].state(["!disabled"])
        self.refresh(run)
        if handle.exception():
            self.status.set("실행 중단   ·   " + type(handle.exception()).__name__)
        else:
            events = handle.result()["events"]
            final = events[-1]
            reason = final["detail"].get("reason") or events[-2]["detail"].get("selection_reason")
            labels = {"pipeline_checkpoint_scope_changed": "복구 보류 · 단계의 승인 기록이 변경됐습니다",
                      "pipeline_dependency_unavailable": "복구 보류 · 연결된 버전의 승인을 확인하세요",
                      "confirmed_result": "확인한 결과 재사용", "settlement_rule": "정산 규칙", "local_rule": "로컬 규칙",
                      "approved_pipeline": "승인된 계산식 연결", "approved_expression": "승인된 계산식", "repair_candidate": "대체 후보 · 검증 필요",
                      "new_candidate": "신규 후보 · 검증 필요", "fallback_unavailable": "모델 서버 연결 불가",
                      "no_approved_expression_or_model": "승인된 계산식 또는 모델이 필요합니다"}
            self.status.set(final["state"] + ("   ·   " + labels.get(reason, reason) if reason else ""))

    def close(self):
        if self.pending:
            messagebox.showinfo("AXI", "실행 중인 작업을 취소하거나 완료한 뒤 종료하세요.")
            return
        self.worker.shutdown(wait=False)
        self.window.destroy()

    def _research_view(self, text):
        self.view.configure(state="normal")
        self.view.delete("1.0", "end")
        self.view.insert("end", text)
        self.view.configure(state="disabled")

    def pin_research(self):
        from .domains import research_review
        self.research_base = None
        self._research_view("비교 기준으로 사용할 연구 실행을 선택하세요.")
        data = research_review(self.selected())
        self.research_base = data["run_id"]
        self._research_view("비교 기준 " + self.research_base + "\n\n" + data["summary"])
        self.status.set("두 번째 작업 선택 후 작업공간에서 선택한 연구와 비교를 누르세요.")

    def compare_research(self):
        from .domains import compare_research
        self._research_view("비교 기준과 다른 연구를 선택하세요. 두 작업의 주제, 버전, 환경, 현행 값이 같고 "
                            "기준일이 순서대로여야 합니다. 두 원본과 기록을 확인하세요.")
        require(self.research_base, "select baseline first")
        data = compare_research(self.research_base, self.selected())
        self._research_view(data["summary"])
        self.status.set("두 연구의 원본 대조 완료 · " + ("판정 변경" if data["decision_changed"] else "판정 동일"))

    def review_research(self):
        from .domains import research_review
        self.view.configure(state="normal")
        self.view.delete("1.0", "end")
        self.view.insert("end", "연구 자료와 실행 기록을 확인할 수 없습니다.")
        self.view.configure(state="disabled")
        data = research_review(self.selected())
        self.view.configure(state="normal")
        self.view.delete("1.0", "end")
        self.view.insert("end", data["summary"] + "\n\n실행 " + data["run_id"] +
                         "\n결과 확인값 " + data["artifact"])
        self.view.configure(state="disabled")
        self.status.set("연구 근거 재검토 · 원본과 재계산 결과 일치")

    def result(self):
        from .task import digest
        event = report(self.selected())["events"][-1]
        key = event["detail"].get("artifact")
        require(key and len(key) == 64 and all(c in "0123456789abcdef" for c in key), "no output")
        value = parse(bounded(Path(".axi/objects") / key, 1048576))
        require(digest(value) == key, "output mismatch")
        self.show(value)

    def export_table(self):
        from .transfer import export_table
        result = export_table(self.selected())
        self.show(result)
        self.status.set("HTML 저장됨   ·   " + result["file"])

    def export_run(self):
        from .transfer import export_run
        run = self.selected()
        decision = messagebox.askyesnocancel("실행 기록 내보내기",
            "결과 본문도 포함할까요? 본문에는 입력 자료가 포함될 수 있습니다.\n"
            "아니요를 선택하면 상태, 비용, 버전과 해시만 저장합니다.", default="no")
        if decision is not None:
            result = export_run(run, decision)
            self.show(result)
            self.status.set("저장됨   ·   " + result["file"])

    def inspect(self):
        path = filedialog.askopenfilename(filetypes=[("AXNODE", "*.axnode")])
        if path:
            self.show(inspect_file(Path(path))["entries"])

    def retry_held(self):
        from .storage import retry_held
        source = self.selected()
        result = retry_held(source)
        if result["status"] == "READY":
            self.show(result)
            plan = result["plan"]
            route = "확인된 결과 재사용" if plan["route"] == "L0" else "승인 계산식 실행"
            if not messagebox.askyesno("보류 작업 재접수",
                    f"{source[:8]} · {route} · 버전 {plan['version']}\n"
                    "입력 검사를 통과했습니다. 정답 여부는 확인되지 않았습니다.\n"
                "모델 호출 없이 같은 입력으로 새 대기 작업을 만들까요?",
                    parent=self.window, default="no"):
                self.status.set("재접수 취소 · 원본 유지")
                return
            result = retry_held(source, approve=result["evidence"])
        if result["status"] in ("QUEUED", "EXISTING"):
            self.refresh(result["run_id"])
            if result["status"] == "QUEUED":
                self.auto.set(True)
                self.status.set("재접수 완료 · 자동 선택으로 실행하세요. 모델은 호출하지 않습니다.")
            else:
                self.status.set("이미 연결된 작업이 있습니다. 선택된 작업의 상태를 확인하세요.")
        else:
            reasons = {"input_arithmetic": "현재 입력에서 산술 오류가 발생했습니다.",
                       "input_missing": "계산식에 필요한 키나 항목이 없습니다.",
                       "input_type": "계산식과 입력값의 자료형이 맞지 않습니다.",
                       "expression_rejected": "계산식 또는 자원 한도를 확인하세요.",
                       "not_promoted": "호환되는 승인 계산식이 없습니다.",
                       "missing_write_grant": "원본에 쓰기 권한이 없습니다.",
                       "use_original": "처음 보류된 원본을 선택하세요.",
                       "review_input": "입력과 보류 원인을 검토하세요.",
                       "refresh_required": "승인 조건이 변경됐습니다. 다시 확인하세요."}
            if result.get("reason") == "use_original":
                self.refresh(result["source"])
            self.status.set("보류 유지 · " + reasons.get(result.get("reason"), "작업공간을 확인하세요."))
        self.show(result)

    def activity(self):
        self.activity_panel = ActivityPanel(self)

    def compare(self):
        items = []
        for path in sorted(Path(".axi/runs").glob("*/summary.md")):
            summary = bounded(path, 1048576).decode()
            if summary.startswith(("# Paired diagnostics", "# Backend40 public diagnostics")):
                items.append(parse(summary.split("\n\n", 1)[1]))
        self.show(items)


class RuleLesson:
    """Collect operator labels in memory. Only an approved proposal creates a draft."""
    def __init__(self, desk, path):
        from .task import validate
        from .transform import contract, _example_scope
        self.desk = desk
        self.path = Path(path)
        self.original = bounded(self.path, 65536)
        self.task = validate(parse(self.original))
        _, binding = contract(self.task)
        schema = binding["schema"]
        require(_example_scope(schema, self.task["case"]) and
                self.task["approved_capabilities"] == ["scratch-write"], "unsupported lesson")
        names = {kind: name for name, kind in schema.items()}
        self.items, self.scalar = names["list"], names["int"]
        self.examples = []
        self.proposal = None
        win = self.win = tk.Toplevel(desk.window)
        win.title("AXI   /   규칙 가르치기")
        win.geometry("840x600")
        win.minsize(760, 570)
        win.configure(bg=PAPER)
        head = tk.Frame(win, bg=INK, padx=18, pady=12)
        head.pack(fill="x")
        tk.Label(head, text="규칙 가르치기", fg="white", bg=INK,
                 font=("Segoe UI", 15, "bold")).pack(side="left")
        tk.Label(head, text="로컬 계산   ·   합성 예제", fg="#82efcf", bg=INK).pack(side="right")
        main = ttk.Frame(win, padding=16)
        main.pack(fill="both", expand=True)
        description = ttk.Frame(main)
        description.pack(fill="x")
        self.goal = tk.Text(description, height=3, wrap="word", borderwidth=0, padx=8, pady=4)
        self.goal.insert("end", self.task["objective"])
        self.goal.configure(state="disabled")
        goal_scroll = ttk.Scrollbar(description, orient="vertical", command=self.goal.yview)
        self.goal.configure(yscrollcommand=goal_scroll.set)
        goal_scroll.pack(side="right", fill="y")
        self.goal.pack(fill="x")
        ttk.Label(main, text="입력은 0 이상의 정수입니다. 목록은 쉼표로 구분하고 빈 목록은 []로 입력하세요.").pack(
            anchor="w", pady=(10, 4))
        fields = ttk.Frame(main)
        fields.pack(fill="x")
        self.inputs = []
        columns = (self.items, self.scalar, "정답")
        for i, name in enumerate(columns):
            fields.columnconfigure(i, weight=3 if i == 0 else 1)
            ttk.Label(fields, text=name, width=14, anchor="w").grid(row=0, column=i, sticky="ew")
            value = tk.StringVar(master=win)
            value.trace_add("write", self.invalidate)
            self.inputs.append(value)
            entry = ttk.Entry(fields, textvariable=value, width=18 if not i else 10)
            entry.grid(row=1, column=i, sticky="ew", padx=(0, 6))
            if i == 2:
                self.answer = entry
        self.add_button = ttk.Button(fields, text="예제 추가", command=lambda: desk.guard(self.add))
        self.add_button.grid(row=1, column=3)
        limits = ttk.Frame(main)
        limits.pack(fill="x", pady=(8,0))
        ttk.Label(limits, text="결과 상한 (선택)").pack(side="left")
        self.ceiling = tk.StringVar(master=win)
        ttk.Entry(limits, textvariable=self.ceiling, width=21).pack(side="left", padx=8)
        ttk.Label(limits, text="또는 합계 구간 차감 (시작,끝,차감액)").pack(side="left")
        self.band = tk.StringVar(master=win)
        ttk.Entry(limits, textvariable=self.band, width=24).pack(side="left", padx=6)
        self.band.trace_add("write", self.invalidate)
        self.infer = tk.BooleanVar(master=win, value=False)
        self.infer.trace_add("write", self.invalidate)
        grid = ttk.Frame(main)
        grid.pack(fill="both", expand=True, pady=9)
        self.table = ttk.Treeview(grid, columns=("items","scalar","answer"), show="headings", height=5)
        for col, label, width in zip(("items","scalar","answer"), columns, (345,155,155)):
            self.table.column(col, width=width)
            self.table.heading(col, text=label)
        scroll = ttk.Scrollbar(grid, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(fill="both", expand=True)
        foot = ttk.Frame(main)
        foot.pack(side="bottom", fill="x")
        self.undo_button = ttk.Button(foot, text="마지막 예제 취소", command=lambda: desk.guard(self.undo))
        self.undo_button.pack(side="left")
        ttk.Checkbutton(foot, text="예시로 상한 찾기", variable=self.infer).pack(side="left", padx=10)
        ttk.Button(foot, text="등록 예제 다시 비교", command=lambda: desk.guard(self.evaluate)).pack(side="left")
        self.save_button = ttk.Button(foot, text="초안 저장", command=lambda: desk.guard(self.save))
        self.save_button.pack(side="right")
        self.feedback = tk.StringVar(master=win)
        self.notice = tk.Label(main, textvariable=self.feedback, justify="left", anchor="w", wraplength=686,
                               padx=10, pady=6, bg="#e3f3ed", fg=INK)
        self.notice.pack(side="bottom", fill="x", pady=(0,10))
        self.ceiling.trace_add("write", self.invalidate)
        self.fill(self.task["case"])
        self.undo_button.state(["disabled"])
        self.feedback.set("첫 입력은 명세에서 가져왔습니다. 정답을 확인한 뒤 서로 다른 예제를 3개 이상 추가하세요.")

    def invalidate(self, *_):
        self.proposal = None
        self.save_button.state(["disabled"])
        self.feedback.set("편집한 값을 예제에 추가해야 다시 비교합니다.")

    def fill(self, case):
        values = [", ".join(map(str, case[self.items])) or "[]", str(case[self.scalar]), ""] if case else [""]*3
        for field, value in zip(self.inputs, values):
            field.set(value)
        if case:
            self.answer.focus_set()

    @staticmethod
    def integer(text, *, signed=False):
        import re
        text = text.strip()
        require(re.fullmatch(r"-?[0-9]{1,29}" if signed else r"[0-9]{1,29}", text), "integer")
        number = int(text)
        require(number.bit_length() <= 96, "integer range")
        return number

    def add(self):
        self.invalidate()
        if len(self.examples) >= 32:
            self.feedback.set("예제는 최대 32개입니다. 마지막 예제를 취소하고 다시 입력하세요.")
            return
        raw, scalar, answer = (x.get().strip() for x in self.inputs)
        try:
            require(len(raw) <= 16384 and raw.count(",") < 512, "list limit")
            items = [] if raw == "[]" else [self.integer(v) for v in raw.split(",")]
            case = {self.items:items, self.scalar:self.integer(scalar)}
            expected = self.integer(answer, signed=True)
        except ValueError:
            self.feedback.set("입력 형식을 확인하세요. 목록은 최대 512개이고 정답은 정수입니다.")
            return
        if not self.examples and case != self.task["case"]:
            self.feedback.set("첫 예제는 명세의 입력과 같아야 합니다.")
            return
        if any(pair[0] == case for pair in self.examples):
            self.feedback.set("이미 추가한 입력입니다. 잘못된 예제는 마지막 항목부터 취소하세요.")
            return
        self.examples.append([case, expected])
        row = self.table.insert("", "end", values=(raw, scalar, answer))
        self.table.see(row)
        self.undo_button.state(["!disabled"])
        self.evaluate()

    def undo(self):
        if not self.examples:
            return
        case, _ = self.examples.pop()
        self.table.delete(self.table.get_children()[-1])
        self.fill(case)
        if not self.examples:
            self.undo_button.state(["disabled"])
        self.feedback.set("마지막 예제를 취소했습니다. 정답을 확인해 다시 추가하세요.")

    def discount_band(self):
        text = self.band.get().strip()
        if not text:
            return None
        require(text.count(",") == 2, "band format")
        return [self.integer(v) for v in text.split(",")]

    def evaluate(self):
        from .transform import induce
        self.fill(None)
        n = len(self.examples)
        if n < 3:
            self.feedback.set(f"예제 {n}개 · 다른 입력과 정답을 {3-n}개 이상 더 추가하세요.")
            return
        try:
            ceiling = self.integer(self.ceiling.get()) if self.ceiling.get().strip() else None
        except ValueError:
            self.feedback.set("상한은 2 이상 9223372036854775807 이하의 정수로 입력하세요.")
            return
        try:
            band = self.discount_band()
        except ValueError:
            self.feedback.set("합계 구간은 시작,끝,차감액 순서로 적으세요. 예시 100,200,5")
            return
        result = induce(self.task, self.examples, ceiling=ceiling, band=band, infer_ceiling=self.infer.get())
        if result["status"] == "PROPOSED":
            self.proposal = result
            self.save_button.state(["!disabled"])
            self.feedback.set(f"예제 {n}개 · {result['candidates']}개 식 중 1개 일치 · 별도 검증 필요\n" + result["plan"]["expression"])
        elif result.get("reason") == "conflicting_search":
            self.feedback.set("예시로 상한을 찾으려면 직접 적은 상한과 구간을 비우세요.")
        elif result.get("reason") == "probe_ceiling":
            if result.get("next_input"):
                self.fill(result["next_input"])
                self.feedback.set("상한이 있는지 한 번 더 확인합니다. 위 입력의 실제 정답을 추가하세요.")
            else:
                self.feedback.set("예제가 가득 찼습니다. 서로 다른 초과 사례를 두 개 이상 포함하세요.")
        elif result.get("reason") == "invalid_band":
            self.feedback.set("상한과 구간 중 하나만 적으세요. 구간 시작과 차감액은 0보다 크고 끝보다 작아야 합니다.")
        elif result.get("reason") == "band_coverage":
            self.feedback.set("구간 밖 사례와 구간 안에서 차감 효과가 보이는 사례가 모두 필요합니다.")
        elif result.get("reason") == "ceiling_coverage":
            self.feedback.set("상한 미만의 다른 결과 두 개와 계산 결과가 상한을 초과하는 사례를 넣으세요.")
        elif result.get("reason") == "invalid_ceiling":
            self.feedback.set("상한은 2 이상 9223372036854775807 이하의 정수로 입력하세요.")
        elif result.get("next_input"):
            self.fill(result["next_input"])
            if result["reason"] == "insufficient_examples":
                self.feedback.set(f"예제 {n}개의 정답이 모두 같습니다. 위 입력의 정답을 따로 확인하세요.")
            else:
                self.feedback.set(f"예제 {n}개 · 후보 {result['matches']}개 · 위 입력의 정답을 확인해 추가하세요.")
        else:
            self.feedback.set(f"예제 {n}개 · 식을 확정할 수 없습니다. 입력과 정답을 점검하세요.")

    def save(self):
        from .transform import induce
        proposal = self.proposal
        if not proposal or self.desk.pending is not None:
            self.feedback.set("입력과 진행 중인 작업을 확인하세요.")
            return
        if not messagebox.askyesno("규칙 초안 저장", proposal["plan"]["expression"] +
                "\n명세의 합성 입력을 실행하고 결과와 규칙을 저장합니다. 검증과 승격은 별도입니다.",
                parent=self.win, default="no"):
            return
        if self.proposal is not proposal or self.desk.pending is not None:
            return
        self.invalidate()
        self.feedback.set("저장 보류 · 원본 명세와 입력을 확인하세요.")
        if bounded(self.path, 65536) != self.original:
            self.feedback.set("명세가 바뀌었습니다. 창을 닫고 다시 시작하세요.")
            return
        ceiling = self.integer(self.ceiling.get()) if self.ceiling.get().strip() else None
        result = induce(self.task, self.examples, approve=proposal["evidence"], ceiling=ceiling,
                        band=self.discount_band(), infer_ceiling=self.infer.get())
        if result["status"] != "DRAFT":
            return
        self.win.destroy()
        desk = self.desk
        desk.term.delete(0, "end")
        desk.term.insert(0, result["node"])
        desk.refresh(result["source_run"])
        desk.experiences()
        manager = desk.manager
        record = next(x for x in manager.items if x["node"] == result["node"] and x["version"] == result["version"])
        manager.reload(record["sha256"])
        desk.status.set("초안을 저장했습니다. 훈련에 쓰지 않은 별도 자료로 검증하세요.")


class PinReview:
    def __init__(self, manager, ref, preview):
        self.manager, self.ref, self.proof = manager, ref, preview["evidence"]
        win = self.win = tk.Toplevel(manager.win)
        win.title(f"AXI   /   반례 고정   ·   v{ref[1]}")
        win.transient(manager.win)
        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=f"{ref[0]}   ·   {len(preview['pairs'])}건", wraplength=570).pack(anchor="w")
        ttk.Label(frame, text="아래 정답이 정확한지 확인하세요. 고정하면 같은 업무의 이후 버전과 이전 버전 복귀에 "
                  "이 검사가 필요합니다. 취소할 수 없으므로 오타가 있으면 닫으세요.",
                  wraplength=570).pack(anchor="w", pady=8)
        bar = ttk.Frame(frame)
        bar.pack(side="bottom", fill="x", pady=(10,0))
        self.button = ttk.Button(bar, text="확인한 반례 고정", command=self.confirm)
        self.button.pack(side="right")
        cancel = ttk.Button(bar, text="닫기", command=win.destroy)
        cancel.pack(side="right", padx=8)
        view = tk.Text(frame, width=72, height=13, wrap="word")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=view.yview)
        view.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        view.pack(fill="both", expand=True)
        view.insert("end", json.dumps(preview["pairs"], indent=2, ensure_ascii=False))
        view.configure(state="disabled")
        win.bind("<Escape>", lambda _: win.destroy())
        cancel.focus_set()

    def confirm(self):
        from .transform import pin_rejected
        manager = self.manager
        try:
            require(manager.item and manager.item["sha256"] == self.ref[2], "selection changed")
            result = pin_rejected(*self.ref, approve=self.proof)
        except (ValueError, OSError):
            manager.status.set("고정 보류 · 선택이나 확인 자료가 바뀌었습니다.")
        else:
            manager.reload(self.ref[2])
            manager.status.set(f"반례 {result['count']}건 고정 · 검증 파일을 보관하세요.")
        finally:
            self.win.destroy()


class LessonCheck:
    def __init__(self, manager):
        from .transform import review_challenge
        self.manager = manager
        item = manager.item
        self.ref = item["node"], item["version"], item["sha256"]
        data = self.data = review_challenge(*self.ref)
        win = self.win = tk.Toplevel(manager.win)
        win.title(f"AXI   /   별도 검증   ·   v{item['version']}")
        win.minsize(640, 420)
        frame = ttk.Frame(win, padding=18)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        ttk.Label(frame, text="훈련에 없던 입력 네 건의 정답을 직접 확인하세요.",
                  font=("Segoe UI", 12, "bold")).grid(row=0, column=0, columnspan=3, sticky="w")
        goal = tk.Text(frame, height=4, width=60, wrap="word")
        goal.insert("end", data["objective"])
        goal.configure(state="disabled")
        goal.grid(row=1, column=0, columnspan=3, sticky="ew", pady=10)
        for i, title in enumerate((data["items"], data["scalar"], "확인한 정답")):
            ttk.Label(frame, text=title, wraplength=180).grid(row=2,column=i,sticky="w")
        self.fields = []
        for n, case in enumerate(data["cases"],3):
            for i, key in enumerate((data["items"], data["scalar"])):
                ttk.Label(frame, text=str(case[key])).grid(row=n,column=i,sticky="w")
            entry = ttk.Entry(frame, width=22)
            entry.grid(row=n,column=2,pady=4)
            self.fields.append(entry)
        ttk.Label(frame, text="선택 사항 · 상한이나 예외가 적용되는 새 사례 한 건을 추가하세요. 목록은 쉼표로 구분합니다.",
                  wraplength=560).grid(row=7,column=0,columnspan=3,sticky="w",pady=(10,4))
        self.boundary = []
        for i in range(3):
            entry = ttk.Entry(frame, width=22)
            entry.grid(row=8,column=i,sticky="ew",padx=(0,4))
            self.boundary.append(entry)
        self.repeat = []
        if data["reask"]:
            from tkinter.scrolledtext import ScrolledText
            ttk.Label(frame, text="이전에 틀린 입력입니다. 과거 답을 쓰지 않고 새로 확인합니다.").grid(
                row=9, column=0, columnspan=3, sticky="w", pady=(8, 0))
            box = ScrolledText(frame, height=5, width=60, wrap="word")
            box.grid(row=10, column=0, columnspan=3, sticky="nsew")
            frame.rowconfigure(10, weight=1)
            for i, case in enumerate(data["reask"], 1):
                box.insert("end", f"{i}. {data['items']} = {case[data['items']]}    "
                           f"{data['scalar']} = {case[data['scalar']]}\n정답  ")
                field = ttk.Entry(box, width=30)
                self.repeat.append(field)
                box.window_create("end", window=field)
                box.insert("end", "\n")
            box.configure(state="disabled")
        saved = len(data.get("pinned", []))
        self.feedback = tk.StringVar(master=win, value=(f"고정 반례 {saved}건 포함 · " if saved else "") +
                                     "불일치하면 초안을 격리합니다. 통과해도 승격은 별도입니다.")
        ttk.Label(frame,textvariable=self.feedback,wraplength=560).grid(row=11,column=0,columnspan=3,
                                                                        sticky="w",pady=10)
        self.button = ttk.Button(frame,text="정답 저장 및 검증",command=self.submit)
        self.button.grid(row=12,column=2,sticky="e")
        self.fields[0].focus_set()

    def submit(self):
        from .transform import check_lesson
        original = [x.get() for x in self.fields + self.boundary + self.repeat]
        try:
            answers = [RuleLesson.integer(x, signed=True) for x in original[:4]]
            require(len(set(answers)) >= 2, "distinct answers")
        except ValueError:
            self.feedback.set("네 칸 모두 정수를 입력하세요. 서로 다른 정답이 두 개 이상 필요합니다.")
            return
        extra = None
        raw, number, target = (v.strip() for v in original[4:7])
        if raw or number or target:
            try:
                require(len(raw) <= 16384 and raw.count(",") < 512, "list limit")
                items = [] if raw == "[]" else [RuleLesson.integer(v) for v in raw.split(",")]
                case = {self.data["items"]:items, self.data["scalar"]:RuleLesson.integer(number)}
                require(case not in self.data["cases"], "duplicate")
                extra = [case, RuleLesson.integer(target, signed=True)]
            except ValueError:
                self.feedback.set("추가 사례는 새로운 목록과 정수, 정답을 모두 적거나 세 칸 모두 비우세요.")
                return
        try:
            reanswers = [RuleLesson.integer(v, signed=True) for v in original[7:]]
        except ValueError:
            self.feedback.set("이전에 틀린 입력의 정답도 빠짐없이 정수로 입력하세요.")
            return
        if not messagebox.askyesno("별도 검증", f"입력과 정답 {(5 if extra else 4)+len(self.data.get('pinned', []))+len(reanswers)}건을 .axi/checks에 저장하고 확인합니다. "
                                   "한 건이라도 다르면 이 초안을 격리합니다. 계속할까요?",
                                   parent=self.win, default="no"):
            return
        if original != [x.get() for x in self.fields + self.boundary + self.repeat]:
            self.feedback.set("답이 변경됐습니다. 다시 확인하세요.")
            return
        try:
            result = check_lesson(*self.ref, self.data, answers, extra=extra, reanswers=reanswers)
        except Exception:
            self.feedback.set("검증 보류 · 훈련 입력 중복, 초안 상태와 저장 위치를 확인하세요.")
            return
        self.win.destroy()
        self.manager.reload(self.ref[2])
        self.manager.status.set("검증 통과 · 승격 대기" if result["state"] == "validated" else "불일치 · 격리")
        messagebox.showinfo("확인 자료 보관 위치", result["file"], parent=self.manager.win)


class ExperienceManager:
    def __init__(self, desk):
        self.desk = desk
        self.win = tk.Toplevel(desk.window)
        self.win.title("AXI   /   경험 관리")
        self.win.geometry("920x580")
        self.win.minsize(790, 440)
        self.term = tk.StringVar(value=desk.term.get())
        top = ttk.Frame(self.win, padding=10)
        top.pack(fill="x")
        field = self.search_field = ttk.Entry(top, textvariable=self.term, width=32)
        field.pack(side="left", padx=5)
        field.bind("<Return>", lambda _: self.reload())
        ttk.Button(top, text="검색", command=self.reload).pack(side="left")
        self.status = tk.StringVar()
        ttk.Label(top, textvariable=self.status).pack(side="right")
        self.buttons = {}
        self.buttons["repair"] = ttk.Button(top, text="수정 후보", command=lambda: self.handle("repair"))
        self.buttons["repair"].pack(side="left", padx=5)
        self.buttons["challenge"] = ttk.Button(top, text="정답 입력", command=lambda: self.handle("challenge"))
        self.buttons["challenge"].pack(side="left")
        notices = ttk.Frame(self.win, padding=(10, 0, 10, 5))
        notices.pack(fill="x")
        for action, title in (("notice_out", "실패 경고 저장"), ("notice_in", "사본 경고 대조"),
                              ("pin", "반례 고정"), ("assess", "명세 대조")):
            self.buttons[action] = ttk.Button(notices,text=title,command=lambda op=action: self.handle(op))
            self.buttons[action].pack(side="left",padx=4)
        ttk.Label(notices,text="명세 대조는 실행 없이 조건만 확인합니다.").pack(side="left",padx=8)
        bar = ttk.Frame(self.win, padding=10)
        bar.pack(side="bottom", fill="x")
        for action, label in (("verify", "검증"), ("revalidate", "재검증"), ("impact", "영향 확인"), ("promote", "승격"), ("rollback", "이전판 복귀"),
                              ("revoke", "승인 철회"), ("export", "노드 내보내기")):
            self.buttons[action] = ttk.Button(bar, text=label, command=lambda op=action: self.handle(op))
            self.buttons[action].pack(side="left", padx=3)
        self.list = ttk.Treeview(self.win, columns=("name", "node", "version", "state"),
                                 show="headings", selectmode="browse", height=5)
        for col, label, width in (("name", "표시 이름", 156), ("node", "노드 ID", 290),
                                  ("version", "버전", 75), ("state", "상태", 128)):
            self.list.column(col, width=width)
            self.list.heading(col, text=label)
        self.list.pack(fill="x", padx=12)
        self.list.bind("<<TreeviewSelect>>", lambda _: self.detail())
        self.info = tk.Text(self.win, bg="white", fg=INK, font=("Consolas", 10), wrap="word",
                            padx=12, pady=12, state="disabled")
        self.info.pack(fill="both", expand=True, padx=12, pady=10)
        self.reload()

    def reload(self, selected=None):
        self.list.delete(*self.list.get_children())
        self.items = search(self.term.get())
        self.status.set(f"{len(self.items)}개 버전" if self.items else "일치하는 버전 없음")
        for i, item in enumerate(self.items):
            self.list.insert("", "end", iid=str(i), values=(item["name"], item["node"],
                                                            item["version"], item["status"]))
        chosen = next((i for i, item in enumerate(self.items) if item["sha256"] == selected), None)
        if chosen is None and (len(self.items)==1 or (self.items and not self.term.get().strip())):
            chosen = 0
        if chosen is not None:
            self.list.selection_set(str(chosen))
            self.list.see(str(chosen))
        elif self.items:
            self.status.set(f"{len(self.items)}개 버전 · 직접 선택하세요")
        self.detail()

    def display(self, value):
        self.info.configure(state="normal")
        self.info.delete("1.0", "end")
        self.info.insert("end", json.dumps(value, ensure_ascii=False, indent=2))
        self.info.configure(state="disabled")

    def detail(self):
        ids = self.list.selection()
        self.item = self.items[int(ids[0])] if ids else None
        self.impact_after = 0
        self.buttons["impact"].configure(text="영향 확인")
        for action, button in self.buttons.items():
            calculation = self.item and self.item["family"] == "backend.transform"
            states = {"notice_out": ["quarantined"] if calculation else [],
                      "notice_in": ["promoted"] if calculation else [],
                      "assess": ["draft", "validated", "promoted", "retired", "revoked", "quarantined"],
                      "pin": ["quarantined"] if self.item and "induction" in self.item else [],
                      "challenge": ["draft"] if self.item and "induction" in self.item else [],
                      "repair": ["quarantined"] if self.item and self.item["family"] == "backend.transform" else [],
                      "impact": ["retired", "quarantined", "revoked"]
                      if self.item and self.item["family"] == "backend.transform" else [],
                      "revalidate": ["promoted"] if self.item and self.item["family"] == "backend.transform" else [],
                      "verify": ["draft"], "promote": ["validated"], "rollback": ["retired"],
                      "export": ["promoted"], "revoke": ["draft", "validated", "promoted", "retired"]}
            button.state(["!disabled" if self.item and self.item["status"] in states[action] else "disabled"])
        if not self.item:
            self.display({"안내":"노드 ID와 버전을 확인하고 목록에서 직접 선택하세요."} if self.items else
                         {"검색 예시":["백엔드 정산","상한 초안","backend prices","격리"]})
            return
        from .registry import details
        self.display(details(self.item["node"], self.item["version"]))

    def handle(self, action):
        from .registry import verify, change
        from .transform import CoverageHold
        from .node import write_package
        if not self.item:
            return
        name, version = self.item["node"], self.item["version"]
        try:
            if action == "notice_out":
                from .transform import export_notice
                try:
                    result = export_notice(name, version)
                except ValueError:
                    self.status.set("재검증 실패로 격리된 버전을 확인하세요.")
                    return
                messagebox.showinfo("실패 경고 파일", result["file"], parent=self.win)
                return
            if action == "notice_in":
                from .transform import apply_notice
                paths = []
                for title in ("사본에서 저장한 경고 JSON", "최초 검증 자료 JSON", "별도로 확인한 추가 정답 JSON"):
                    file = filedialog.askopenfilename(parent=self.win, title=title, filetypes=[("JSON", "*.json")])
                    if not file:
                        return
                    paths.append(Path(file))

                def inputs():
                    return [parse(bounded(p, limit)) for p,limit in zip(paths,(4096,65536,65536))]

                preview = apply_notice(name, version, *inputs())
                if preview["status"] != "MISMATCH":
                    self.status.set("실패 재현 보류 · 버전과 검증 자료를 확인하세요.")
                    return
                prompt = (f"{name}  v{version}\n최초 자료 오류 행 {preview['original_failed_rows']}  "
                          f"추가 자료 오류 행 {preview['failed_rows']}\n"
                          "이 경고는 발신자를 인증하지 않습니다. 정답을 별도로 확인했나요? "
                          "확인하면 이 사본의 버전을 격리하고 반례를 등록합니다.")
                if not messagebox.askyesno("사본 경고 대조", prompt, parent=self.win, default="no"):
                    return
                result = apply_notice(name, version, *inputs(), approve=preview["evidence"])
                self.reload(self.item["sha256"])
                self.status.set(f"격리 · 반례 {result['conflicts']}건")
                return
            if action == "assess":
                from .registry import assess
                sha = self.item["sha256"]
                file = filedialog.askopenfilename(parent=self.win,title="대조할 작업 명세 선택",
                                                  filetypes=[("TaskSpec","*.json")])
                if not file:
                    return
                if not self.item or self.item["sha256"] != sha:
                    self.status.set("선택이 바뀌었습니다. 다시 선택하세요.")
                    return
                report = assess(name,version,sha,parse(bounded(Path(file),65536)))
                self.display(report)
                if report["status"]=="COMPATIBLE":
                    match = "환경 변경 · 이전 환경의 값 제외" if report.get("environment")=="changed" else "조건 일치"
                    self.status.set(f"{match} · 자동 경로 {report['auto_route']} · 미실행")
                else:
                    reasons = {"not_active":"승격 상태 확인", "invalid_spec":"명세 형식 확인",
                               "family_changed":"업무 종류 다름","selection_changed":"선택 변경",
                               "contract_changed":"입력 또는 업무 조건 다름", "output_changed":"출력 조건 다름",
                               "write_grant_missing":"쓰기 권한 없음", "environment_changed":"환경 다름",
                               "dependency_unavailable":"자료 승인 또는 유효기간 확인",
                               "outside_example_scope":"학습 범위 밖"}
                    self.status.set("대조 보류 · " + reasons.get(report["reason"],"원장 및 근거 확인"))
                return
            if action == "pin":
                from .transform import pin_rejected
                ref = name, version, self.item["sha256"]
                try:
                    preview = pin_rejected(*ref)
                except (ValueError, OSError):
                    self.status.set("고정 보류 · 활성 버전, 첫 검증 파일과 기존 반례를 확인하세요.")
                    return
                self.display({"필수 검증으로 고정할 입력과 정답":preview["pairs"]})
                self.pin_window = PinReview(self, ref, preview)
                return
            if action == "challenge":
                try:
                    self.challenge = LessonCheck(self)
                except (ValueError, OSError):
                    self.status.set("검증 보류 · 훈련 중복, 이전 검증 파일과 고정한 반례를 확인하세요.")
                return
            if action == "repair":
                from .transform import repair
                files = []
                for label in ("격리된 버전의 최초 검증 묶음", "실패한 재검증 묶음 또는 선택한 오답의 별도 정답"):
                    filename = filedialog.askopenfilename(parent=self.win, title=label,
                                                          filetypes=[("JSON", "*.json")])
                    if not filename:
                        return
                    files.append(parse(bounded(Path(filename), 65536)))
                args = (name, version, files[0])
                evidence = (dict(failed_checks=files[1]) if isinstance(files[1], list)
                            else dict(corrections=[(self.desk.selected(), files[1])]))
                proposal = repair(*args, **evidence)
                self.display(proposal)
                if proposal["status"] != "PROPOSED":
                    reason = proposal.get("reason", "원본과 반례 확인 필요")
                    reasons = {"failed_checks_required": "격리 당시 재검증 묶음을 선택하세요.",
                               "failed_checks_mismatch": "재검증 파일의 내용과 순서를 확인하세요.",
                               "unexpected_failed_checks": "개별 실행의 정답 파일을 선택하세요.",
                               "repair_suite_limit": "두 묶음 합계가 48쌍을 넘었습니다."}
                    self.status.set("후보 보류 · " + reasons.get(reason, reason))
                    return
                if not messagebox.askyesno("수정 초안 저장",
                        f"조건을 통과한 후보 1개 · {proposal['total']}건 대조\n"
                        f"{proposal['expression'][:180]}\n새 버전 초안으로 저장할까요? "
                        "승격 전 별도 검증이 필요합니다.", parent=self.win, default="no"):
                    return
                saved = repair(*args, approve=proposal["evidence"], **evidence)
                self.reload()
                self.display(saved)
                self.status.set("수정 초안 저장 완료" if saved["status"] == "DRAFT" else "승인 보류")
                return
            if action == "impact":
                from .audit import impact
                result = impact(name, version, self.impact_after)
                self.impact_after = result.get("next_after") or 0
                self.buttons["impact"].configure(text="다음 결과" if self.impact_after else "영향 확인")
                self.display(result)
                self.status.set("영향 확인 · " + result["status"])
                return
            if action == "revalidate":
                from .transform import revalidate
                suites = []
                for label in ("최초 검증에 사용한 JSON", "새 입력과 독립 정답 3~64쌍 JSON"):
                    filename = filedialog.askopenfilename(parent=self.win, title=label,
                                                          filetypes=[("Checks", "*.json")])
                    if not filename:
                        return
                    suites.append(parse(bounded(Path(filename), 65536)))
                if not messagebox.askyesno("재검증", "실패하면 이 버전을 격리합니다. 통과해도 이전 결과 재사용 "
                                           "승인이 만료됩니다. 계속할까요?", parent=self.win):
                    return
                result = revalidate(name, version, *suites)
            elif action == "verify":
                probes = None
                if self.item["family"] == "backend.transform":
                    filename = filedialog.askopenfilename(parent=self.win, filetypes=[("Checks", "*.json")])
                    if not filename:
                        return
                    probes = parse(bounded(Path(filename), 65536))
                result = verify(name, version, probes)
            elif action == "export":
                result = write_package(name, expected_version=version)
            else:
                reason = simpledialog.askstring("AXI", f"{name}   v{version}\n{action} 사유를 입력하세요.",
                                                parent=self.win)
                if not reason:
                    return
                if action == "revoke" and not messagebox.askyesno(
                        "승인 철회", "이 버전의 승인을 철회하면 되돌릴 수 없습니다. 계속할까요?", parent=self.win):
                    return
                result = change(name, version, action, reason)
            self.reload(self.item["sha256"])
            self.status.set(result.get("state", "내보내기 완료"))
            if action == "revalidate":
                self.status.set("재검증 통과 · 기존 결과 승인 만료" if result["state"] == "promoted"
                                else "불일치 · 버전 격리 및 자동 사용 중단")
            if action == "export":
                messagebox.showinfo("노드 내보내기", result["file"], parent=self.win)
        except CoverageHold as exc:
            self.status.set(f"검증 보류 · 미실행 분기 {exc.missing}/{exc.total}개 · 양쪽 경로를 확인할 입력을 추가하세요.")
        except Exception as exc:
            self.status.set("처리 보류   ·   " + type(exc).__name__)


def _compare_distinct(compare, left, right):
    from .storage import _transfer_folder
    if _transfer_folder(left[0]).samefile(_transfer_folder(right[0])):
        raise RestoreHold("same_backup")
    return compare(left, right)


def _backup_summary(result):
    if result["status"] == "IDENTICAL":
        return "백업 일치", ("두 백업의 목록과 내용이 같습니다.\n"
                          "최신 상태나 실행 승인을 보장하지 않습니다.")
    require(result.get("reason") == "different_snapshots", "unexpected comparison")
    conflict = result["active_but_revoked_elsewhere"]
    active = result["active_only"]
    warnings = []
    for side, here, there in (("left", "원본", "복귀본"), ("right", "복귀본", "원본")):
        if conflict[side]:
            warnings.append(f"{here}에서 활성 · {there}에서 철회  {conflict[side]}건")
    title = "승인 충돌 · 실행 보류" if warnings else "백업 차이 · 검토 필요"
    lines = [title, *warnings]
    if warnings:
        lines.append("철회 내역을 확인할 때까지 실행하지 마세요.")
    lines.append("")
    for label, group in (("작업", "tasks"), ("파일", "files")):
        row = result[group]
        lines.append(f"{label}   원본만 {row['left_only']}건 · 복귀본만 {row['right_only']}건 · 공통 항목 변경 {row['changed']}건")
    lines.extend(["", f"활성 버전   원본만 {active['left']}건 · 복귀본만 {active['right']}건",
                  "복원 위치나 다른 원장 항목도 차이를 만들 수 있습니다.",
                  "두 백업을 모두 보존하세요. 자동 병합하지 않습니다."])
    return title, "\n".join(lines)


def backup_inputs(window, role=""):
    prefix = role+" · " if role else ""
    folder = filedialog.askdirectory(parent=window, title=prefix+"AXI 백업 폴더 선택", mustexist=True)
    if not folder:
        return None
    proof = simpledialog.askstring(prefix+"백업 대조", "별도로 보관한 백업 확인값 (evidence)", parent=window)
    if not proof or not proof.strip():
        return None
    authority = simpledialog.askstring(prefix+"권한 대조", "신뢰하는 원본의 최신 권한 확인값 (authority)", parent=window)
    if not authority or not authority.strip():
        return None
    return Path(folder), proof.strip(), authority.strip()


def backup_dialog(window, *, restore=False):
    from .storage import snapshot_check
    args = backup_inputs(window)
    if not args:
        return None
    if restore and not messagebox.askyesno("백업 복원",
            f"{Path.cwd()}에 작업공간을 복원합니다. 권한이 최신이며 원본 사용을 중단했나요?",
            parent=window, default="no"):
        return None
    return snapshot_check(*args, restore=restore)


def start(*, restore=False):
    window = tk.Tk()
    result = None
    if restore:
        window.withdraw()
        try:
            result = backup_dialog(window, restore=True)
        except Exception:
            messagebox.showerror("복원 보류", "확인값과 백업 상태, 대상 폴더를 확인하세요. "
                                 "기존 작업공간에는 복원할 수 없습니다.", parent=window)
        if not result:
            window.update_idletasks()
            window.destroy()
            return 3
        window.deiconify()
    desk = Desk(window)
    if result:
        desk.show(result)
        desk.status.set("복원 완료 · 새 권한 확인값을 별도 보관하세요.")
    window.mainloop()
    return 0


class ActivityPanel:
    labels = {"COMPLETED": "완료", "HOLD": "보류", "FAILED": "실패", "CANCELLED": "취소",
              "UNVERIFIED": "검수 필요", "QUEUED": "대기", "RUNNING": "실행 중", "PAUSED": "정지",
              "CANCEL_REQUESTED": "취소 요청", "PAUSE_REQUESTED": "정지 요청", "SUSPENDED": "정지 중",
              "EVALUATING": "평가 중", "PRECHECK": "사전 검사"}
    reasons = {"preflight_result_changed": "입력 검사와 결과 불일치", "retry_plan_changed": "재접수 승인 변경", "missing_write_grant": "쓰기 권한 없음", "no_approved_expression_or_model": "승인 계산식·모델 없음",
               "expired": "자료 만료", "disputed": "자료 충돌", "expired_and_disputed": "자료 만료 및 충돌",
               "settlement_conflict": "정산 금액 충돌", "record_mismatch": "명세·기록·결과물 확인 필요",
               "other": "원본 기록 확인", "unsupported_contract": "지원하지 않는 명세"}

    def __init__(self, desk):
        self.desk = desk
        self.win = tk.Toplevel(desk.window)
        self.win.title("AXI   /   실행 현황")
        self.win.geometry("1020x650")
        self.win.minsize(780, 520)
        top = tk.Frame(self.win, bg=INK, padx=18, pady=12)
        top.pack(fill="x")
        tk.Label(top, text="실행 현황", fg="white", bg=INK, font=("Segoe UI", 15, "bold")).pack(side="left")
        self.page = tk.StringVar(self.win)
        tk.Label(top, textvariable=self.page, bg=INK, fg="#82efcf").pack(side="right")
        body = ttk.Frame(self.win, padding=12)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="현재 페이지의 분야별 집계   ·   시간은 측정된 마지막 시도의 중앙값   ·   — 미기록").pack(anchor="w")
        self.summary = self.grid(body, [("분야", 180), ("전체", 56), ("완료", 56), ("보류", 56),
                                        ("실패", 56), ("취소", 56), ("기타", 56), ("검수 필요", 84),
                                        ("호출 수 (기록 건)", 124), ("ms (측정 건)", 120)], 5)
        self.focus = tk.BooleanVar(self.win, value=False)
        nav = ttk.Frame(body)
        nav.pack(fill="x", pady=8)
        ttk.Checkbutton(nav, text="보류·실패·검수 필요만", variable=self.focus, command=self.draw).pack(side="left")
        for title, fn in [("새로고침", self.reset), ("이전", self.previous), ("다음", self.next),
                          ("작업대에서 열기", self.open)]:
            ttk.Button(nav, text=title, command=lambda action=fn: desk.guard(action)).pack(side="left", padx=3)
        self.rows = self.grid(body, [("순번", 65), ("분야", 175), ("상태", 90), ("경로", 84), ("호출", 60),
                                     ("ms", 96), ("사유", 250)], 7, expand=True)
        self.rows.bind("<Double-1>", lambda _: desk.guard(self.open))
        self.rows.bind("<Return>", lambda _: desk.guard(self.open))
        self.reset()

    @staticmethod
    def grid(parent, headers, height, expand=False):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=expand)
        columns = [name for name, _ in headers]
        table = ttk.Treeview(frame, columns=columns, show="headings", height=height, selectmode="browse")
        for name, size in headers:
            table.heading(name, text=name)
            table.column(name, minwidth=size, width=size, anchor="w")
        for direction, side, fill, view in (("horizontal", "bottom", "x", table.xview),
                                             ("vertical", "right", "y", table.yview)):
            bar = ttk.Scrollbar(frame, orient=direction, command=view)
            bar.pack(side=side, fill=fill)
            table.configure(**{fill+"scrollcommand": bar.set})
        table.pack(fill="both", expand=True)
        return table

    def reset(self):
        self.load([None], None)

    def previous(self):
        if len(self.pages) > 1:
            self.load(self.pages[:-1], self.data["snapshot"])

    def next(self):
        cursor = self.data["next_before"]
        if cursor is not None:
            self.load(self.pages + [cursor], self.data["snapshot"])

    def load(self, pages, snapshot):
        from .audit import activity
        data = activity(before=pages[-1], snapshot=snapshot)
        if data["status"] == "HOLD":
            self.data = dict(groups=[], items=[], next_before=None, snapshot=0)
            self.pages = [None]
            self.draw()
            self.page.set("자료 확인 불가 · 작업공간 검수 필요")
            return
        self.pages, self.data = pages, data
        self.draw()

    def draw(self):
        def ms(value):
            return "—" if value is None else f"{value / 1000000:,.2f}"
        self.summary.delete(*self.summary.get_children())
        self.rows.delete(*self.rows.get_children())
        for group in self.data["groups"]:
            states = group["states"]
            counts = [states.get(key, 0) for key in ("COMPLETED", "HOLD", "FAILED", "CANCELLED")]
            check = states.get("UNVERIFIED", 0)
            calls = group["model_calls"]
            self.summary.insert("", "end", values=(group["family"], group["total"], *counts,
                    group["total"]-sum(counts)-check, check,
                    f"{calls if calls is not None else '—'} ({group['known_calls']})",
                    f"{ms(group['median_ns'])} ({group['timed']})"))
        self.links = {}
        for item in self.data["items"]:
            state = item["state"]
            if self.focus.get() and state not in ("HOLD", "FAILED", "UNVERIFIED"):
                continue
            reason = item["reason"]
            iid = self.rows.insert("", "end", values=(item["seq"], item["family"], self.labels[state],
                item["route"] or "—", "—" if item["model_calls"] is None else item["model_calls"],
                ms(item["attempt_ns"]), self.reasons.get(reason, reason or "")))
            self.links[iid] = item["run_id"]
        self.page.set(f"{len(self.pages)}쪽   ·   {len(self.links)} / {len(self.data['items'])}건 표시"
                      + ("   ·   마지막" if self.data["next_before"] is None else ""))

    def open(self):
        selected = self.rows.selection()
        if selected and self.links[selected[0]]:
            self.desk.refresh(self.links[selected[0]])
            self.desk.window.lift()
