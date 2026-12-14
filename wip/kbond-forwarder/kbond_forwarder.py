# -*- coding: utf-8 -*-
"""
케이본드 호가 전달기 — v0.2 (wip: 실제 전송 경로는 아직 미검증)

'[채권] 블커본드' 방에 올라오는 호가를 실시간으로 읽어서, forward_bonds.txt에 적힌
종목만 골라 정리된 형태로 다른 창에 보냄.
  - 지금(2026-12-14) 기본 전송 대상: '[채권] Test' 방 (사용자가 테스트용으로 만든 방)
  - 실전 대상: '1:N 대화' 창 (`--to 1n`) — 1:N 창에 사용자가 체크한 사람들에게 나감.
    프로그램은 수신자 체크 상태를 절대 건드리지 않음.

사용법 (관리자 권한 PowerShell — 케이본드가 관리자 권한으로 떠 있어서 필요):
    python kbond_forwarder.py                  # 제어창(ON/OFF 버튼), 보낼 곳 = Test 방. 시작은 항상 OFF.
    python kbond_forwarder.py --to 1n          # 보낼 곳 = 1:N 대화 창
    python kbond_forwarder.py --replay 300     # 블커본드 최근 300줄로 "보냈을 문구"만 출력(전송 안 함)
    python kbond_forwarder.py --dry-seconds 60 # 60초간 실시간 감지만(전송 안 함)

메시지 분류와 보내는 형태 (2026-12-14 사용자 확정):
  우선순위 순서로 하나에만 해당시킴.
  1) 거래(ㅎㅈ 포함):        "26-8 625- 자툴 ㅎㅈ"         -> "26-8 625 거래"
  2) 교체(호가 있음):         "통당 775 팔고 구통 76 사자"   -> "통당 775- 구통 76+ 교체"
  3) 단일 호가:               "26-8 625 팔자 20억"           -> "26-8 625- 20억"
     세트 = "세트" / "셋" / 숫자 두 개("765 77-", "625/63-") -> "26-8 625 63세트- 30억"
     (숫자 두 개는 서로 1bp 이내일 때만 세트로 인정 — "795 100 사자"처럼 수량이 앞에 온
      경우를 세트로 잘못 읽지 않기 위함. 1bp 넘게 차이 나면 그 메시지는 건너뜀)
  4) 상대가격:                "23-10 +2원팔자"               -> "23-10 +2원 팔자"
  5) 스프레드 교체(호가 없음): "26-8 팔고 26-2 사는 교체 -0.5 자툴" -> 원문 그대로
  6) 회사채(만기일+사자/팔자 등): 원문 그대로(서명만 뗌, 두 줄 메시지는 한 줄로 합침)
  공통: 사자/팔자는 +/-로, 수량은 억 단위로 표기(없으면 생략), 원 발신자 서명은 뺌.

forward_bonds.txt (전달 대상 목록):
  - 국고채 코드/별칭(25-10, 통당 ...)  -> 해당 종목의 1)~5)
  - 그 밖의 단어(산금, 대한항공 ...)   -> 그 단어가 들어간 회사채 호가
  - "회사채전체"                        -> 회사채 호가 전부
  교체는 두 종목 중 하나라도 목록에 있으면 보냄.

안전장치:
- 중복 실행 차단(뮤텍스). 구버전 watcher가 안 꺼진 채 또 떠서 두 번 반응한 사고(2026-12-14 로그로 확인) 재발 방지.
- 같은 내용(수량 제외)은 DEDUP_SEC(60초) 안에 다시 안 보냄 — 여러 딜러가 같은 호가/같은 체결에 ㅎㅈ를 줄줄이 달아도 1번만.
- 보낼 곳 입력창에 사용자가 쓰던 글이 있으면 보류(남의 초안에 덧붙여 보내는 사고 방지).
- 입력 후 Enter 전에 입력창 내용을 다시 읽어 의도한 문구와 정확히 같을 때만 Enter. 다르면 지우고 취소.
- pywinauto type_keys에서 + ^ % ~ ( ) { } [ ] 는 특수키라 이스케이프("625+"가 Shift로 깨지는 문제).
- 화면 잠금 중엔 Windows가 입력을 막아 실패 → 보류로 기록(사용자 결정: 잠금 해제 후에만 동작).

알려진 한계:
- 실제 전송(입력+Enter)은 아직 사용자 PC에서 실측 전. Test 방에서 먼저 확인할 것.
  1:N 창은 Enter가 전송인지도 미확인 — 전송 후 입력창이 안 비면 로그에 경고.
- 전송하는 순간 키보드 포커스를 보낼 곳 창으로 가져감 — 다른 창에서 타이핑 중이면 방해될 수 있음.
"""

import argparse
import datetime
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)

import win32gui  # noqa: E402

from kbond_common import (  # noqa: E402
    BOND_ALIASES,
    ensure_single_instance,
    find_compose_box,
    find_history_box,
    find_room_window,
    get_focused_hwnd,
    get_new_suffix,
    get_text_fast,
    get_text_length_fast,
    is_admin,
    strip_signature,
)

SOURCE_ROOM_TITLE = "[채권] 블커본드"
TARGETS = {
    # 키: (창 제목, 입력창 클래스) — 2026-12-14 실측
    "test": ("[채권] Test", "TRxRichEdit"),
    "1n": ("1:N 대화", "TRichEdit"),
}
DEFAULT_TARGET = "test"
BONDS_FILE = os.path.join(HERE, "forward_bonds.txt")
LOG_PATH = os.path.join(HERE, "kbond_forwarder.log")
CORP_ALL_KEYWORD = "회사채전체"

POLL_MS = 300
DEDUP_SEC = 60
MAX_KEEP_CHARS = 20000
REATTACH_EVERY_SEC = 5

# ── 메시지 분류 규칙 ─────────────────────────────────────────────────
# 대화 한 줄 머리: "이름 (HH:MM:SS) : 내용". 이름에 공백이 있는 경우("bgc 정재우")도 있어서 .+?
HEADER_RE = re.compile(r"^(?P<sender>.+?)\s*\((?P<time>\d{2}:\d{2}:\d{2})\)\s*:\s*(?P<msg>.*)$")
SYSTEM_LINE_RE = re.compile(r"님이 (입장|퇴장)")
ANGLE_SIG_RE = re.compile(r"\s*<[^<>]*>\s*$")

BOND_PAT = r"\d{2}-\d{1,2}|" + "|".join(BOND_ALIASES)
# 종목코드 앞에 숫자/글자가 붙어 있으면 종목이 아님("대한항공107-2", "KB지주49-2"의 "07-2"/"49-2" 오인 방지)
_NB = r"(?<![0-9A-Za-z가-힣\-./])"
_Q = r"(?P<q1>\d{2,3})(?:(?:\s*/\s*|\s+)(?P<q2>\d{2,3}))?"

LEG_RE = re.compile(
    _NB + r"(?P<bond>" + BOND_PAT + r")\s+" + _Q +
    r"\s*(?:세트|셋)?\s*"
    r"(?P<dir>[+\-]|사자|팔자|사고|팔고|사는|파는)(?!\d)"
    r"(?:\s+(?P<qty>\d{1,4})(?![\d.\-])\s*억?)?"
)
TRADE_RE = re.compile(_NB + r"(?P<bond>" + BOND_PAT + r")\s+" + _Q + r"(?!\d)")
REL_RE = re.compile(
    _NB + r"(?P<bond>" + BOND_PAT + r")\s*(?P<adj>[+\-]\d+(?:\.\d+)?)\s*원\s*(?P<dir>사자|팔자)"
)
BOND_TOKEN_RE = re.compile(_NB + r"(?P<bond>" + BOND_PAT + r")(?![\d가-힣])")
CORP_DATE_RE = re.compile(r"(?<![\d.])\d{2}\.\d{1,2}\.\d{1,2}(?!\d)|(?<![\d/])\d{1,2}/\d{1,2}(?![\d/])")
CORP_DIR_RE = re.compile(r"사자|팔자|매도|매수")
CONFIRM_MARK = "ㅎㅈ"

_SIGN = {"+": "+", "사자": "+", "사고": "+", "사는": "+", "-": "-", "팔자": "-", "팔고": "-", "파는": "-"}
_SWITCH_ONLY_WORDS = {"사고", "사는", "팔고", "파는"}


def _quote_value(s):
    """호가 숫자를 bp 단위로: '62'->62, '625'->62.5"""
    return int(s) / 10.0 if len(s) == 3 else float(int(s))


def _quote_text(q1, q2):
    """세트면 'A B세트', 아니면 'A'. 세트 두 숫자가 1bp 넘게 차이 나면 None(세트로 인정 안 함)."""
    if not q2:
        return q1
    diff = abs(_quote_value(q1) - _quote_value(q2))
    if diff == 0 or diff > 1.0:
        return None
    return "%s %s세트" % (q1, q2)


def _collapse(s):
    return re.sub(r"\s+", " ", s).strip()


def _item(kind, text, key, bonds=(), corp=False):
    return {"kind": kind, "text": text, "key": key, "bonds": list(bonds), "corp": corp}


def classify(msg):
    """서명 뗀 메시지 본문 -> 보낼 항목 리스트(대부분 0~1개). 위 docstring의 우선순위대로."""
    msg = _collapse(msg)
    if not msg:
        return []

    # 1) 거래
    if CONFIRM_MARK in msg:
        m = TRADE_RE.search(msg)
        if not m:
            return []
        q = _quote_text(m.group("q1"), m.group("q2")) or m.group("q1")
        b = m.group("bond")
        return [_item("거래", "%s %s 거래" % (b, q), ("거래", b, q), [b])]

    # 2)·3) 호가 있는 교체 / 단일 호가
    legs = []
    for m in LEG_RE.finditer(msg):
        q = _quote_text(m.group("q1"), m.group("q2"))
        if q is None:
            continue
        d = m.group("dir")
        legs.append({"bond": m.group("bond"), "quote": q, "sign": _SIGN[d],
                     "switch_word": d in _SWITCH_ONLY_WORDS, "qty": m.group("qty")})
    if len(legs) == 2 and legs[0]["sign"] != legs[1]["sign"]:
        a, b = legs
        qty = b["qty"] or a["qty"]
        text = "%s %s%s %s %s%s 교체" % (a["bond"], a["quote"], a["sign"], b["bond"], b["quote"], b["sign"])
        if qty:
            text += " %s억" % qty
        key = ("교체", a["bond"], a["quote"], a["sign"], b["bond"], b["quote"], b["sign"])
        return [_item("교체", text, key, [a["bond"], b["bond"]])]
    if legs and not any(l["switch_word"] for l in legs) and len({l["sign"] for l in legs}) == 1:
        out = []
        for l in legs:
            text = "%s %s%s" % (l["bond"], l["quote"], l["sign"])
            if l["qty"]:
                text += " %s억" % l["qty"]
            out.append(_item("호가", text, ("호가", l["bond"], l["quote"], l["sign"]), [l["bond"]]))
        return out

    # 4) 상대가격
    m = REL_RE.search(msg)
    if m:
        text = "%s %s원 %s" % (m.group("bond"), m.group("adj"), m.group("dir"))
        return [_item("상대가격", text, ("상대가격", text), [m.group("bond")])]

    # 5) 스프레드 교체(호가 없음) — 원문 그대로
    if "교체" in msg:
        bonds = [m.group("bond") for m in BOND_TOKEN_RE.finditer(msg)]
        if len(set(bonds)) >= 2:
            return [_item("스프레드교체", msg, ("스프레드교체", msg), bonds)]

    # 6) 회사채 — 원문 그대로
    if CORP_DATE_RE.search(msg) and CORP_DIR_RE.search(msg):
        return [_item("회사채", msg, ("회사채", msg), corp=True)]

    return []


def group_messages(lines):
    """이력 줄들을 메시지 단위로 묶음. 머리줄 다음의 이어지는 줄(두 줄짜리 회사채 호가 등)은 합침.
    청크 맨 앞의, 머리줄 없는 이어지는 줄은 이전 청크 소속이라 버림."""
    msgs, cur = [], None
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        m = HEADER_RE.match(s)
        if m:
            cur = {"sender": m.group("sender"), "parts": [m.group("msg")], "raw": s}
            msgs.append(cur)
        elif SYSTEM_LINE_RE.search(s) and len(s) < 40:
            cur = None
        elif cur is not None:
            cur["parts"].append(s)
            cur["raw"] += " / " + s
    for mm in msgs:
        body = strip_signature(" ".join(mm["parts"]).strip())
        mm["body"] = ANGLE_SIG_RE.sub("", body)  # "<흥국증권 6742-3607>" 형태 서명도 뗌(2026-12-14 실데이터)
    return msgs


# ── 전달 대상 목록 ──────────────────────────────────────────────────
_CODE_RE = re.compile(r"^(?:" + BOND_PAT + r")$")


class BondList:
    """forward_bonds.txt — 실행 중에 고쳐도 다음 폴링에서 자동으로 다시 읽음."""

    def __init__(self, path):
        self.path = path
        self.mtime = None
        self.codes, self.keywords, self.corp_all = set(), set(), False

    def refresh(self):
        try:
            m = os.path.getmtime(self.path)
        except OSError:
            had = self.mtime is not None
            self.mtime, self.codes, self.keywords, self.corp_all = None, set(), set(), False
            return had
        if m == self.mtime:
            return False
        self.mtime = m
        codes, keywords, corp_all = set(), set(), False
        with open(self.path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.split("#", 1)[0].strip()
                if not line:
                    continue
                if line == CORP_ALL_KEYWORD:
                    corp_all = True
                elif _CODE_RE.match(line):
                    codes.add(line)
                else:
                    keywords.add(line)
        self.codes, self.keywords, self.corp_all = codes, keywords, corp_all
        return True

    def empty(self):
        return not (self.codes or self.keywords or self.corp_all)

    def describe(self):
        parts = sorted(self.codes) + sorted(self.keywords) + ([CORP_ALL_KEYWORD] if self.corp_all else [])
        return ", ".join(parts) or "(비어있음)"

    def wants(self, item):
        if item["corp"]:
            return self.corp_all or any(k in item["text"] for k in self.keywords)
        return any(b in self.codes for b in item["bonds"])


# ── 전달기 ──────────────────────────────────────────────────────────
_TYPE_KEYS_SPECIAL = re.compile(r"([+^%~(){}\[\]])")


def escape_for_type_keys(text):
    return _TYPE_KEYS_SPECIAL.sub(r"{\1}", text)


def ts():
    return datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]


def write_log_file(line):
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


class Forwarder:
    def __init__(self, log, target_key=DEFAULT_TARGET, can_send=True):
        self.log = log
        self.target_title, self.target_class = TARGETS[target_key]
        self.can_send = can_send
        self.enabled = False
        self.bonds = BondList(BONDS_FILE)
        self.recent = {}
        self.stats = {"detected": 0, "sent": 0, "held": 0, "offlist": 0}
        self.src_hwnd = None
        self.prev_text = ""
        self.prev_len = 0
        self.target_box = None
        self._last_attach_try = 0.0
        self._last_attach_err = None

    def attach_source(self):
        h = find_history_box(find_room_window(SOURCE_ROOM_TITLE)).handle
        self.src_hwnd = h
        self.prev_text = get_text_fast(h)
        self.prev_len = len(self.prev_text)
        self.log("감시 시작: %s (기존 이력 %d자는 무시, 이후 새 메시지만 처리)" % (SOURCE_ROOM_TITLE, self.prev_len))

    def attach_target(self):
        self.target_box = find_compose_box(find_room_window(self.target_title), class_name=self.target_class)
        return self.target_box

    def set_enabled(self, on):
        if on:
            reason = None
            if not self.can_send:
                reason = "이 실행 모드에서는 전송할 수 없음"
            elif not is_admin():
                reason = "관리자 권한이 아님(케이본드가 관리자 권한이라 입력이 막힘) — PowerShell을 관리자 권한으로 다시 실행"
            elif self.bonds.empty():
                reason = "전달할 종목이 없음 — forward_bonds.txt에 종목을 적어주세요"
            else:
                try:
                    self.attach_target()
                except Exception as e:
                    reason = "'%s' 창/입력창을 못 찾음 (%s) — 그 창을 열어두세요" % (self.target_title, e)
            if reason:
                self.log("[ON 거부] " + reason)
                return False
        self.enabled = on
        self.log(("전송 ON — 지금부터 '%s'에 실제로 보냅니다" % self.target_title) if on
                 else "전송 OFF — 감지·로그만 합니다(전송 안 함)")
        return True

    def poll(self):
        if self.bonds.refresh():
            self.log("전달 대상 목록: %s" % self.bonds.describe())
            if self.bonds.keywords:
                # 국고채 코드/별칭이 아닌 줄은 회사채 단어로만 쓰임 — 종목 별칭을 넣었는데 모르는 별칭이면 여기서 드러남
                self.log("[알림] 다음은 국고채 종목으로 인식 안 되어 '회사채 단어'로만 처리됩니다: %s "
                         "(국고채 별칭이면 kbond_common.py의 BOND_ALIASES에 추가 필요)"
                         % ", ".join(sorted(self.bonds.keywords)))

        if self.src_hwnd is None or not win32gui.IsWindow(self.src_hwnd):
            now = time.time()
            if now - self._last_attach_try < REATTACH_EVERY_SEC:
                return
            self._last_attach_try = now
            try:
                self.attach_source()
                self._last_attach_err = None
            except Exception as e:
                if str(e) != self._last_attach_err:
                    self.log("[대기] 블커본드 창을 못 찾음 — 창을 열어두면 자동으로 연결합니다 (%s)" % e)
                    self._last_attach_err = str(e)
                self.src_hwnd = None
            return

        n = get_text_length_fast(self.src_hwnd)
        if n == self.prev_len:
            return
        cur = get_text_fast(self.src_hwnd)
        suffix = get_new_suffix(self.prev_text, cur, log=self.log)
        self.prev_text = cur[-MAX_KEEP_CHARS:]
        self.prev_len = len(cur)
        if suffix:
            self.handle_lines(suffix.split("\r\n"))

    def handle_lines(self, lines, replay=False):
        for mm in group_messages(lines):
            for item in classify(mm["body"]):
                self.stats["detected"] += 1
                text = item["text"]
                if not self.bonds.wants(item):
                    self.stats["offlist"] += 1
                    if replay:
                        self.log("[목록외·%s] %s   <= %s" % (item["kind"], text, mm["raw"]))
                    continue
                now = time.time()
                if not replay:
                    last = self.recent.get(item["key"])
                    if last is not None and now - last < DEDUP_SEC:
                        self.log("[중복 생략] %s (%d초 안에 이미 처리)" % (text, DEDUP_SEC))
                        continue
                    self.recent[item["key"]] = now
                if self.enabled and not replay:
                    self.send(text, mm["raw"])
                else:
                    self.log("[OFF·전송안함·%s] 보냈을 문구: %s   <= %s" % (item["kind"], text, mm["raw"]))

    def hold(self, text, reason):
        self.stats["held"] += 1
        self.log("[보류] %s — %s" % (text, reason))

    def send(self, text, raw):
        try:
            box = self.target_box
            if box is None or not win32gui.IsWindow(box.handle):
                box = self.attach_target()
            if get_text_length_fast(box.handle) > 0:
                self.hold(text, "'%s' 입력창에 작성 중인 글이 있음" % self.target_title)
                return
            t0 = time.perf_counter()
            if get_focused_hwnd() != box.handle:
                box.click_input()
            box.type_keys(escape_for_type_keys(text), with_spaces=True, pause=0.01)
            typed = _collapse(get_text_fast(box.handle))
            if typed != text:
                box.type_keys("^a{DEL}")
                self.hold(text, "입력창 내용이 의도와 다름(%r) — 지우고 전송 취소" % typed)
                return
            box.type_keys("{ENTER}")
            t1 = time.perf_counter()
            self.stats["sent"] += 1
            self.log("[전송] %s  (%dms)  <= %s" % (text, (t1 - t0) * 1000, raw))
            time.sleep(0.15)
            if get_text_length_fast(box.handle) > 0:
                self.log("[경고] Enter 후에도 '%s' 입력창이 비지 않음 — Enter로 전송이 안 되는 창일 수 "
                         "있음. 전송 OFF 후 확인 필요" % self.target_title)
        except Exception as e:
            self.hold(text, "전송 실패: %s (화면 잠금 중이면 잠금 해제 후 들어오는 호가부터 다시 보냄)" % e)


# ── 실행 모드 ──────────────────────────────────────────────────────
def console_log(msg):
    line = "[%s] %s" % (ts(), msg)
    print(line, flush=True)
    write_log_file(line)


def run_replay(n_lines, target_key):
    fw = Forwarder(console_log, target_key, can_send=False)
    fw.bonds.refresh()
    console_log("전달 대상 목록: %s" % fw.bonds.describe())
    h = find_history_box(find_room_window(SOURCE_ROOM_TITLE)).handle
    lines = get_text_fast(h).split("\r\n")[-n_lines:]
    console_log("[replay] 블커본드 최근 %d줄로 시험 (전송 안 함, 중복 생략도 안 함)" % len(lines))
    fw.handle_lines(lines, replay=True)
    console_log("[replay 결과] 인식 %(detected)d건 / 목록외 %(offlist)d건" % fw.stats)


def run_dry(seconds, target_key):
    fw = Forwarder(console_log, target_key, can_send=False)
    end = time.time() + seconds
    console_log("[dry] %d초간 실시간 감지만 (전송 안 함)" % seconds)
    while time.time() < end:
        try:
            fw.poll()
        except Exception as e:
            console_log("[오류] %s" % e)
        time.sleep(POLL_MS / 1000)
    console_log("[dry 결과] 인식 %(detected)d건 / 목록외 %(offlist)d건" % fw.stats)


def run_gui(target_key, smoke_seconds=None):
    import tkinter as tk

    target_title = TARGETS[target_key][0]
    root = tk.Tk()
    root.title("케이본드 호가 전달기 — 블커본드 → %s" % target_title)
    root.geometry("720x480")

    btn = tk.Button(root, font=("맑은 고딕", 16, "bold"), height=2)
    btn.pack(fill="x", padx=8, pady=(8, 4))
    stats_var = tk.StringVar()
    tk.Label(root, textvariable=stats_var, anchor="w", font=("맑은 고딕", 10)).pack(fill="x", padx=8)
    frame = tk.Frame(root)
    frame.pack(fill="both", expand=True, padx=8, pady=8)
    sb = tk.Scrollbar(frame)
    sb.pack(side="right", fill="y")
    lb = tk.Listbox(frame, font=("맑은 고딕", 9), yscrollcommand=sb.set)
    lb.pack(side="left", fill="both", expand=True)
    sb.config(command=lb.yview)

    def log(msg):
        line = "[%s] %s" % (ts(), msg)
        write_log_file(line)
        lb.insert("end", line)
        if lb.size() > 500:
            lb.delete(0, lb.size() - 500)
        lb.see("end")

    fw = Forwarder(log, target_key, can_send=True)

    def refresh_button():
        if fw.enabled:
            btn.config(text="전송 ON → %s   (누르면 OFF)" % target_title, bg="#2e7d32", fg="white",
                       activebackground="#1b5e20")
        else:
            btn.config(text="전송 OFF   (누르면 ON → %s)" % target_title, bg="#757575", fg="white",
                       activebackground="#616161")

    def toggle():
        fw.set_enabled(not fw.enabled)
        refresh_button()

    btn.config(command=toggle)
    refresh_button()
    log("시작 — 전송은 OFF로 시작합니다. 보낼 곳: '%s'" % target_title)
    if not is_admin():
        log("[경고] 관리자 권한이 아님 — 이 상태로는 ON이 거부됩니다(감지·로그는 됨)")

    def tick():
        try:
            fw.poll()
        except Exception as e:
            log("[오류] %s" % e)
        s = fw.stats
        stats_var.set("인식 %d · 전송 %d · 보류 %d · 목록외 %d   |   대상: %s" % (
            s["detected"], s["sent"], s["held"], s["offlist"], fw.bonds.describe()))
        root.after(POLL_MS, tick)

    root.after(10, tick)
    if smoke_seconds:
        root.after(int(smoke_seconds * 1000), root.destroy)
    root.mainloop()


def main():
    ap = argparse.ArgumentParser(description="케이본드 블커본드 → (Test 방 | 1:N) 호가 전달기")
    ap.add_argument("--to", choices=sorted(TARGETS), default=DEFAULT_TARGET,
                    help="보낼 곳: test=[채권] Test 방(기본), 1n=1:N 대화 창")
    ap.add_argument("--replay", type=int, metavar="N", help="블커본드 최근 N줄로 시험(전송 안 함)")
    ap.add_argument("--dry-seconds", type=int, metavar="S", help="S초간 실시간 감지만(전송 안 함)")
    ap.add_argument("--gui-smoke", type=float, metavar="S", help=argparse.SUPPRESS)  # 개발용
    args = ap.parse_args()

    if args.replay:
        run_replay(args.replay, args.to)
        return
    if args.dry_seconds:
        run_dry(args.dry_seconds, args.to)
        return
    if not ensure_single_instance("forwarder"):
        print("이미 kbond_forwarder.py가 실행 중입니다 — 중복 전송을 막기 위해 종료합니다.")
        sys.exit(1)
    run_gui(args.to, smoke_seconds=args.gui_smoke)


if __name__ == "__main__":
    main()
