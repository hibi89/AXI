"""Drive packaged or source Tk in a fresh process. Dialog responses are synthetic."""
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch


def offline(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.system"):
        os._exit(98)


sys.addaudithook(offline)
sys.path.insert(0, sys.argv[1])
from axi import ui, registry, storage, model, node
from argparse import Namespace

assert str(Path(ui.__file__)).startswith(sys.argv[1])
model.Ollama.generate = lambda *a, **kw: os._exit(97)
root = ui.tk.Tk()
errors = []
root.report_callback_exception = lambda kind, exc, trace: errors.append(kind.__name__)
desk = ui.Desk(root)
menu = desk.transfer_menu
task = Path("fixtures/cart.json")
validation = Path("fixtures/cart-validation.json")
raw = task.read_bytes()
checks = validation.read_bytes()


def begin(file):
    with patch.object(ui.filedialog, "askopenfilename", return_value=str(file)):
        menu.invoke("규칙 가르치기")
    lesson = desk.lesson
    lesson.win.geometry("760x570")
    root.update()
    assert not errors, errors
    for widget in (lesson.add_button, lesson.save_button, lesson.undo_button, lesson.notice, lesson.table):
        dx = widget.winfo_rootx()-lesson.win.winfo_rootx()
        dy = widget.winfo_rooty()-lesson.win.winfo_rooty()
        assert widget.winfo_ismapped() and min(dx,dy) >= 0
        assert dx+widget.winfo_width() <= lesson.win.winfo_width()
        assert dy+widget.winfo_height() <= lesson.win.winfo_height()
    return lesson


def add(lesson, a,b,c):
    for var, value in zip(lesson.inputs,(a,b,c)):
        var.set(value)
    lesson.add_button.invoke()
    assert not errors, errors


def prepare(lesson):
    assert [x.get() for x in lesson.inputs] == ["50, 90", "10", ""]
    lesson.inputs[2].set("130")
    lesson.add_button.invoke()
    add(lesson,"50,90","10","999")
    assert len(lesson.examples) == 1 and "이미" in lesson.feedback.get()
    for bad in ("-1", "1.2", "1,"*512+"2", "9"*30):
        add(lesson,bad,"1","2")
        assert len(lesson.examples) == 1 and "형식" in lesson.feedback.get()
    add(lesson,"8,11,1","4","16")
    add(lesson,"2,4","2","4")
    assert lesson.save_button.instate(["disabled"])
    assert [x.get() for x in lesson.inputs] == ["1", "2", ""]
    lesson.inputs[2].set("0")
    lesson.add_button.invoke()
    assert "max(0,sum(prices)-discount)" in lesson.feedback.get()
    assert lesson.save_button.instate(["!disabled"])
    lesson.inputs[2].set("123")
    assert lesson.save_button.instate(["disabled"]) and lesson.proposal is None
    lesson.undo_button.invoke()
    assert len(lesson.examples) == 3
    add(lesson,"1","2","0")
    assert lesson.save_button.instate(["!disabled"])


def confirm(lesson, accept):
    with patch.object(ui.messagebox, "askyesno", return_value=accept) as dialog:
        lesson.save_button.invoke()
    assert dialog.call_args.kwargs["default"] == "no" and not errors, errors


if sys.argv[2:] == ["check"]:

    def dialog(values):
        lesson = begin(task)
        prepare(lesson)
        confirm(lesson, True)
        root.update()
        manager = desk.manager
        manager.buttons["challenge"].invoke()
        root.update()
        win = manager.challenge
        assert win.button.winfo_ismapped() and not errors
        assert [x.get() for x in win.fields] == [""]*4
        win.button.invoke()
        assert "정수" in win.feedback.get()
        for field,value in zip(win.fields, values):
            field.insert(0,str(value))
        return win


    try:
        answers = [0,4,0,115]
        win = dialog(answers)
        with patch.object(ui.messagebox,"askyesno",return_value=False) as ask:
            win.button.invoke()
            assert ask.call_args.kwargs["default"] == "no"
        assert not Path(".axi/checks").exists()
        def edit(*a, **k):
            win.fields[1].insert(0,"3")
            return True
        with patch.object(ui.messagebox,"askyesno",side_effect=edit):
            win.button.invoke()
        assert "변경" in win.feedback.get() and not Path(".axi/checks").exists()
        def revoke(*a, **k):
            registry.change(*win.ref[:2],"revoke","synthetic")
            return True
        with patch.object(ui.messagebox,"askyesno",side_effect=revoke):
            win.button.invoke()
        assert "보류" in win.feedback.get() and not Path(".axi/checks").exists()
        win.win.destroy()
        proofs = []
        for values, target in [(answers,"validated"),([0,4,0,100],"quarantined")]:
            win = dialog(values)
            with patch.object(ui.messagebox,"askyesno",return_value=True), patch.object(ui.messagebox,"showinfo") as info:
                win.button.invoke()
            assert not errors and desk.manager.item["status"] == target
            assert desk.manager.buttons["promote"].instate(["!disabled" if target=="validated" else "disabled"])
            file = Path(info.call_args.args[1])
            import hashlib
            saved = json.loads(file.read_bytes())
            assert saved == [[x,y] for x,y in zip(win.data["cases"],values)]
            sha = hashlib.sha256(file.read_bytes()).hexdigest()
            assert sha == file.stem
            proofs.append(sha)
        assert len(set(proofs)) == 2
        print(json.dumps(dict(validated=True,quarantined=True,stale=True,files=proofs)))
    finally:
        desk.worker.shutdown()
        root.destroy()

else:

    try:
        altered = Path("changed.json")
        altered.write_bytes(raw)
        lesson = begin(altered)
        prepare(lesson)
        confirm(lesson, False)
        assert registry.search("") == []
        original = json.loads(raw)
        original["environment_fingerprint"] = "other"
        altered.write_text(json.dumps(original), encoding="utf8")
        confirm(lesson, True)
        assert "바뀌" in lesson.feedback.get() and not registry.search("")
        assert not desk.queue.get_children()
        with storage.ledger() as db:
            assert db.execute("SELECT count(*) FROM tasks").fetchone()[0] == 0
        lesson.win.destroy()
        lesson = begin(task)
        prepare(lesson)
        confirm(lesson, True)
        root.update()
        manager = desk.manager
        item = manager.item
        assert item["status"] == "draft" and len(registry.search("")) == 1
        assert manager.buttons["promote"].instate(["disabled"])
        assert manager.buttons["export"].instate(["disabled"])
        with patch.object(ui.filedialog, "askopenfilename", return_value=str(validation)):
            manager.buttons["verify"].invoke()
        assert manager.item["status"] == "validated"
        with patch.object(ui.simpledialog, "askstring", return_value="synthetic"):
            manager.buttons["promote"].invoke()
        assert manager.item["status"] == "promoted"
        with patch.object(ui.messagebox, "showinfo") as notice:
            manager.buttons["export"].invoke()
        package = Path(notice.call_args.args[1])
        assert node.preflight(package)["status"] == "MATCH"
        totals = []
        for prices, discount, expected in [([2,8], 15, 0), ([12,16,5], 6, 27)]:
            spec = json.loads(raw)
            spec["case"] = dict(prices=prices, discount=discount)
            run = storage.submit(spec)
            events = node.operate(Namespace(op="run", file=package, run_id=run))["events"]
            assert events[-1]["state"] == "COMPLETED"
            assert events[-2]["detail"]["model_calls"] == 0 and events[-2]["detail"]["route"] == "AXNODE"
            answer = json.loads(Path(".axi/workspaces",run,"out/result.json").read_bytes())
            assert answer == {"value":expected}
            totals.append(expected)
        lesson = begin(task)
        prepare(lesson)
        for n in range(28):
            add(lesson, str(100+n), "1", str(99+n))
        assert len(lesson.examples) == 32
        add(lesson, "199", "1", "198")
        assert len(lesson.examples) == 32 and "32" in lesson.feedback.get()
        assert lesson.save_button.instate(["disabled"])
        lesson.undo_button.invoke()
        add(lesson, "127", "1", "126")
        confirm(lesson, True)
        assert desk.manager.item["version"] == 2 and desk.manager.item["status"] == "draft"
        assert node.preflight(package)["status"] == "MATCH"
        assert raw == task.read_bytes() and checks == validation.read_bytes() and not errors, errors
        print(json.dumps(dict(totals=totals, model_calls=0, stale=True, declined=True, retained=True, limit=32, minimum=[760,570],
                              tk=root.tk.call("info","patchlevel"), examples=len(item["induction"]["pairs"]))))
    finally:
        desk.worker.shutdown()
        root.destroy()
