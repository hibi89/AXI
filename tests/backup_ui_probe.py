"""Run in a fresh interpreter with just the chosen AXI distribution or source."""
import json
import os
import sys
import time
from pathlib import Path
from unittest.mock import patch


def offline(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.system"):
        os._exit(98)


sys.addaudithook(offline)
sys.path.insert(0, sys.argv[1])
from axi import ui

assert str(Path(ui.__file__)).startswith(sys.argv[1])
data = json.load(sys.stdin)
initial, same, rebound, left, right, broken = data["refs"]
win = ui.tk.Tk()
desk = ui.Desk(win)
win.update()
menu = desk.transfer_menu
index = menu.index("두 백업 비교")
states = []


def use(a, b, *, cancel=False):
    folders = [a[0], "" if cancel else b[0]]
    with patch.object(ui.filedialog, "askdirectory", side_effect=folders) as choose, \
            patch.object(ui.simpledialog, "askstring", side_effect=[*a[1:], *b[1:]]) as ask:
        menu.invoke(index)
        assert choose.call_count == 2
        assert choose.call_args_list[0].kwargs["title"].startswith("원본")
        assert choose.call_args_list[1].kwargs["title"].startswith("복귀본")
        assert ask.call_count == (2 if cancel else 4)
        if not cancel:
            pending = desk.pending
            assert pending is not None, desk.status.get()
            menu.invoke(index)
            assert desk.pending is pending and choose.call_count == 2
        end = time.monotonic()+12
        while desk.pending is not None:
            assert time.monotonic() < end
            win.update()
            time.sleep(.01)
    text = desk.view.get("1.0", "end").strip()
    state = desk.status.get()
    assert desk.view.cget("state") == "disabled"
    assert not any(v in text+state for v in data["private"]+list(a)+list(b))
    states.append(state)
    return text, state


try:
    text, status = use(initial, same)
    assert status == "백업 일치" and "보장하지 않습니다" in text
    text, status = use(initial, same, cancel=True)
    assert status == "비교 취소" and "같습니다" not in text
    text, status = use(initial, initial)
    assert "같은 폴더" in status and "비교 보류" in text
    text, status = use(initial, rebound)
    assert "검토 필요" in status and "철회" not in text
    for a, b, active, revoked in ((left, right, "원본", "복귀본"), (right, left, "복귀본", "원본")):
        text, status = use(a, b)
        assert "승인 충돌" in status and f"{active}에서 활성 · {revoked}에서 철회  1건" in text
        assert f"{revoked}에서 활성" not in text
        for label, group in (("작업", "tasks"), ("파일", "files")):
            counts = data["expected"][group]
            x, y = counts["left_only"], counts["right_only"]
            if a == right:
                x, y = y, x
            assert f"{label}   원본만 {x}건 · 복귀본만 {y}건 · 공통 항목 변경 {counts['changed']}건" in text
    for b, reason in (([right[0], right[1], left[2]], "권한이 일치하지"), (broken, "누락되거나 변경")):
        text, status = use(left, b)
        assert reason in status and "비교 보류" in text and "철회" not in text
    text, status = use(initial, same)
    assert status == "백업 일치" and "승인 충돌" not in text
    print(json.dumps(dict(states=states, tk=win.tk.call("info", "patchlevel"), cases=len(states))))
finally:
    desk.worker.shutdown()
    win.destroy()
