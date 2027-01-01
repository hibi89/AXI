"""Bounded, read-only inputs for AX ZERO's free-form workbench."""
import json
import re
import unicodedata

MAX_ROWS = 512
MAX_VALUE = 1_000_000_000
UNITS = ("시간", "개월", "만원", "분", "초", "회", "일", "명", "원", "점", "개", "건", "장",
         "대", "권", "곳", "병", "매", "개입", "박", "주", "달", "년", "통", "잔", "박스",
         "켤레", "석", "쪽", "km", "세트", "kg", "g", "cm", "mm", "m", "h", "L", "ml", "%")
UNIT_RE = "|".join("초(?!과)" if u=="초" else u for u in sorted(UNITS, key=len, reverse=True))
KEY = r"[A-Za-z가-힣][A-Za-z0-9_가-힣]{0,23}"
VALUE = r"[a-zA-Z가-힣0-9_][가-힣A-Za-z0-9_ -]{0,47}"
HEADER = re.compile(rf"({KEY})(?:\(({UNIT_RE})\))?")
AMOUNT = re.compile(rf"(0|[1-9][0-9]{{0,9}})\s*({UNIT_RE})?")
BAD_KEYS = {"constructor", "prototype", "tostring", "valueof", "hasownproperty"}

REASONS = {
    "input": "한 가지 업무를 800자 이내로 적어 주세요.",
    "table": "열 이름과 자료를 함께 넣어 주세요. 탭 또는 쉼표로 나눈 표와 항목별 메모를 읽습니다.",
    "header": "열 이름이 겹치거나 형식이 불명확해요. 각 열에 짧고 다른 이름을 붙여 주세요.",
    "cell": "빈칸이나 읽을 수 없는 값이 있어요. 정수와 짧은 분류명으로 채워 주세요.",
    "unit": "열의 단위와 질문의 단위가 다르거나 한 열에 여러 단위가 있어요.",
    "schema": "처음 읽은 자료와 열 이름, 자료형 또는 단위가 달라졌습니다.",
    "size": "한 번에 12열, 512행까지 처리합니다. 도중에 잘라 계산하지 않습니다.",
    "meaning": "대상 조건이나 예외의 뜻이 불명확해요. 열 이름과 기준을 한 번 더 적어 주세요.",
    "field": "어느 항목을 가리키는지 정할 수 없어요. 해당 열 이름과 분류 값을 함께 적어 주세요.",
    "action": "구할 값이 불분명해요. 건수, 합계, 최솟값, 최댓값, 중앙값, 중복 제거 후 개수, 목록 중 하나를 지정해 주세요.",
    "operation": "단순 선별과 집계를 벗어난 변경이나 별도 계산 조건이 있어 보류합니다.",
    "number": "숫자와 조건을 연결하지 못했어요. 열, 기준값, 포함 여부를 적어 주세요.",
    "logical": "조건의 묶음이나 적용 순서를 한 가지로 정할 수 없습니다.",
    "contradiction": "모든 조건을 동시에 만족할 수 없어요. 범위나 제외 조건을 확인해 주세요.",
    "coverage": "해석되지 않은 조건이 남아 있습니다. 누락된 내용을 확인해 주세요.",
    "budget": "검사할 조합이 너무 많아요. 독립적인 업무로 나눠 주세요.",
    "unverified": "검산을 통과한 단일 해석을 찾지 못했습니다.",
    "empty": "대상 행이 없어 최솟값, 최댓값 또는 중앙값을 정할 수 없어요.",
    "candidate": "후보가 허용된 비교와 집계 형태를 벗어났습니다.",
    "model": "모델의 해석을 독립적으로 확인할 수 없습니다.",
    "certificate": "원문과 검증 결과가 일치하지 않습니다.",
}


class Hold(ValueError):
    def __init__(self, reason, *, word=None):
        super().__init__(reason)
        self.word=word


def need(check, reason):
    if not check:
        raise Hold(reason)


def hold(reason):
    key=str(reason)
    out=dict(status="HOLD",reason=key,message=REASONS.get(key,REASONS["meaning"]))
    if getattr(reason,"word",None):
        out["unresolved"]=reason.word
        out["message"]="‘"+reason.word+"’ "+out["message"]
    return out


def clean(s):
    need(type(s) is str and len(s) <= 160_000, "size")
    need(not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060\ufeff\ud800-\udfff]", s), "input")
    return unicodedata.normalize("NFC", s).strip()


def question(s):
    s = " ".join(clean(s).split())
    need(1 <= len(s) <= 800, "input")
    return s


def notes(text):
    """Rows like '단비는 방문 3회, 상태 확정. 모아는 방문 1회, 상태 대기.'"""
    rows = []
    for line in re.split(r"(?:[.;\n]+)\s*", text.rstrip(".;")):
        row = {}
        start = re.fullmatch(rf"({KEY}?)(?:은|는)\s+(.+)", line.strip())
        if start:
            row["이름"] = start[1]
            line = start[2]
        for part in line.split(","):
            m = re.fullmatch(rf"\s*({KEY})(?:\s*[:=]\s*|\s+)([^:=,]+?)\s*", part)
            need(m and m[1] not in row, "table")
            row[m[1]] = m[2]
        need(row and all(set(row) == set(prev) for prev in rows[:1]), "table")
        rows.append(row)
        need(len(rows) <= MAX_ROWS, "size")
    return rows


def table(text):
    if type(text) is list:
        return text
    text = clean(text)
    lines = text.splitlines()
    need(lines, "table")
    sep = next((s for s in ("\t", ",", "|") if s in lines[0]), None)
    if (not sep or len(lines) == 1 or ":" in lines[0] or "=" in lines[0] or
            re.match(rf"{KEY}?(은|는)\s", lines[0])):
        if sep is None and len(lines) > 1 and HEADER.fullmatch(lines[0].strip()):
            sep = "\t"
        else:
            return notes(text)
    header = [x.strip() for x in lines[0].split(sep)]
    need(len(header) == len(set(header)), "header")
    rows = []
    for line in lines[1:]:
        parts = [x.strip() for x in line.split(sep)]
        need(len(parts) == len(header), "table")
        rows.append(dict(zip(header, parts)))
    return rows


def inputs(text, data=None):
    if data is None:
        raw = clean(text)
        lines=raw.splitlines()
        if len(lines)>1:
            text,data=raw.split("\n",1)
            if lines[-1].strip().endswith("?") and not lines[0].strip().endswith("?"):
                text=lines[-1]
                data="\n".join(lines[:-1])
        elif raw.endswith("?") and ". " in raw:
            data,text=raw.rsplit(". ",1)
        else:
            prefix,marker,rest=raw.partition("?")
            need(marker and rest.strip(),"table")
            text,data=prefix+marker,rest
    return question(text), table(data)


def normalize(raw):
    """Return a typed schema and a new row list without modifying the caller."""
    need(type(raw) is list and 0 < len(raw) <= MAX_ROWS, "size")
    need(type(raw[0]) is dict and 1 <= len(raw[0]) <= 12, "header")
    fields = list(raw[0])
    need(all(type(r) is dict and set(r) == set(fields) for r in raw), "table")
    schema, rows = {}, [{} for _ in raw]
    for key in fields:
        head = HEADER.fullmatch(clean(key))
        need(head and head[1] not in schema and head[1].lower() not in BAD_KEYS, "header")
        name, label = head.groups()
        need(name.lower() not in {k.lower() for k in schema}, "header")
        nums, strings, units = [], [], set()
        for r in raw:
            x = r[key]
            need(type(x) in (str, int), "cell")
            if type(x) is int:
                need(0 <= x <= MAX_VALUE, "cell")
                x = str(x)
            x = clean(x)
            a = AMOUNT.fullmatch(x)
            if a:
                need(int(a[1]) <= MAX_VALUE, "cell")
                nums.append(int(a[1]))
                units.add(a[2] or label or "")
            else:
                need(re.fullmatch(VALUE, x) and not re.match(r"^[0-9]", x) and
                     x.casefold() not in ("null", "na", "nan", "none", "미상", "결측"), "cell")
                strings.append(x)
        need(not (nums and strings), "cell")
        need(len(units) <= 1 and (not label or units == {label}), "unit")
        unit = next(iter(units), "")
        schema[name] = {"type": "int" if nums else "text", "unit": unit}
        for row, value in zip(rows, nums or strings, strict=True):
            row[name] = value
    return schema, rows


def profile(schema, rows):
    out = {}
    for name, col in schema.items():
        choices = list(dict.fromkeys(r[name] for r in rows))
        if col["type"] == "int":
            choices = [min(choices), max(choices)]
        out[name] = choices[:12]
    return out


def equal(a, b):
    def dump(x):
        return json.dumps(x, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return dump(a) == dump(b)
