# -*- coding: utf-8 -*-
"""
케이본드 리액션 봇 — 공용 모듈 (kbond_reactor.py 수동 모드 / kbond_watcher.py 자동 감지 모드 공용)

기획안 참고: 케이본드-키워드알림봇-기획안.md 5장(파싱 규칙), 5.5(리액션 사양)
"""

import ctypes
from ctypes import wintypes
import re
import sys
import time

try:
    from pywinauto import Desktop
    from pywinauto.findwindows import ElementNotFoundError
    from pywinauto.timings import Timings
    from pywinauto.timings import TimeoutError as _PwaTimeoutError  # 내장 TimeoutError와 다른 클래스

    Timings.fast()  # 2026-09-04: 기본 대기시간을 줄여 전송 지연 최소화(사용자 체감 2초 -> 단축 목적)
except ImportError:
    print("pywinauto가 설치되어 있지 않습니다. 먼저 설치하세요:")
    print("    python -m pip install pywinauto pywin32")
    sys.exit(1)

# ── 설정 ──────────────────────────────────────────────────────────────
SOLO_ROOM_TITLE = "[채권] 혼자만의 방"     # 리액션(전송) 대상 — 항상 이 방으로만 보냄
WATCH_ROOM_TITLE = "[채권] 혼자만의 방"     # 감지(읽기) 대상 — kbond_watcher.py 에서 사용
# 2026-09-04: 실제 다자 방(블커본드) 대신 '혼자만의 방'에서 감지+전송을 모두 테스트
# (직접 방에 테스트 문구를 쳐서 리액션이 나오는지 확인하는 완전 폐쇄 루프 테스트).
# 실제 감지 대상을 블커본드로 되돌리려면 WATCH_ROOM_TITLE만 "[채권] 블커본드"로 바꾸면 됨.
BOND_ALIASES = ["통당", "구통", "통딱", "국딱"]  # 필요시 추가
REACTION_SUFFIX = "ㅎㅈ"

BOND_CODE_RE = re.compile(r"^\d{2}-\d{1,2}$|^(%s)$" % "|".join(BOND_ALIASES))
DIRECTION_RE = re.compile(r"^[+\-]$|^(사자|팔자)$")

# 실제 채팅 한 줄 형식: "이름 (HH:MM:SS) : 메시지내용 [서명]" 또는 "... (서명)"
CHAT_LINE_RE = re.compile(
    r"^(?P<sender>\S+)\s*\((?P<time>\d{2}:\d{2}:\d{2})\)\s*:\s*(?P<msg>.*)$"
)
SIGNATURE_TAIL_RE = re.compile(r"\s*[\[(][^\[\]()]*[\])]\s*$")

# 메시지 본문에서 "종목 호가(+방향)" 를 뽑아내는 정규식.
# 실제 사례 기준(2026-09-04 블커본드 실관찰): "26-8 625-", "24-1 845+", "19-4 89- ",
# "25-10 80 805세트+" 등 — 호가 뒤에 방향(+/-/사자/팔자)이 붙거나 한 칸 띄고 옴.
BOND_ALT = "|".join(BOND_ALIASES)
MSG_QUOTE_RE = re.compile(
    r"(?:^|\s)(?P<bond>\d{2}-\d{1,2}|%s)\s+"
    r"(?P<quote>\d{2,3}(?:\s+\d{2,3}\s*세트)?)"
    r"\s*(?P<dir>[+\-]|사자|팔자)(?!\d)"
    r"(?:\s+(?P<qty>\d{1,4})(?![\d.\-])\s*억?)?" % BOND_ALT
)
# qty(수량, 억 단위, 선택): "625- 20억", "895- 40", "165- 30 동" 등. 2026-12-14 추가(1:N 전달기용).
# 기존 그룹(bond/quote/dir)은 그대로라 parse_quote_message() 결과는 바뀌지 않음.
# (?!\d): "24-09 24-10 24-11 사자"처럼 종목코드가 연달아 나오는 메시지에서 코드 안의
# "-"를 매도 방향으로 잘못 해석하는 오탐을 막기 위함(2026-09-04 실데이터로 발견/수정).


# ── 빠른 텍스트 읽기 (2026-09-04 발견) ─────────────────────────────────
# pywinauto의 window_text()는 매 호출마다 컨트롤을 다시 찾는 등 오버헤드가 있음.
# 이력 컨트롤(TJvRichEdit)은 raw WM_GETTEXTLENGTH/WM_GETTEXT로 직접 읽으면
# 33만자 기준 각각 ~5ms, ~4.5ms로 훨씬 빠름(실측). EM_GETTEXTRANGE(부분 읽기)는
# 이 커스텀 컨트롤에서 지원 안 해서(0 반환) 매번 전체를 다시 읽는 방식으로 감(그래도 충분히 빠름).
_user32 = ctypes.WinDLL("user32", use_last_error=True)
_WM_GETTEXTLENGTH = 0x000E
_WM_GETTEXT = 0x000D
_user32.SendMessageW.restype = ctypes.c_long
_user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]


def get_text_length_fast(hwnd: int) -> int:
    return _user32.SendMessageW(hwnd, _WM_GETTEXTLENGTH, 0, None)


# ── "이미 그 입력창에 커서/포커스가 가 있으면 클릭 생략" (2026-09-04) ──────────
# 사용자 아이디어: 방을 미리 띄워놓고 커서가 이미 입력창에 있는 상태라면, 굳이
# 마우스로 클릭하지 않고 바로 타이핑만 하면 그만큼 빨라짐. 다만 실제로 포커스가
# 그 입력창에 있는지 확인하지 않고 무조건 생략하면 엉뚱한 창에 타이핑할 위험이
# 있으므로, GetGUIThreadInfo로 "현재 포커스를 가진 컨트롤"을 확인한 뒤에만 생략함.
class _GUITHREADINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("hwndActive", wintypes.HWND),
        ("hwndFocus", wintypes.HWND),
        ("hwndCapture", wintypes.HWND),
        ("hwndMenuOwner", wintypes.HWND),
        ("hwndMoveSize", wintypes.HWND),
        ("hwndCaret", wintypes.HWND),
        ("rcCaret", wintypes.RECT),
    ]


_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.GetWindowThreadProcessId.restype = wintypes.DWORD
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_user32.GetGUIThreadInfo.restype = wintypes.BOOL
_user32.GetGUIThreadInfo.argtypes = [wintypes.DWORD, ctypes.POINTER(_GUITHREADINFO)]


def get_focused_hwnd():
    """지금 이 순간 키보드 포커스를 가진 컨트롤의 hwnd(없으면 None)."""
    fg = _user32.GetForegroundWindow()
    if not fg:
        return None
    tid = _user32.GetWindowThreadProcessId(fg, None)
    info = _GUITHREADINFO()
    info.cbSize = ctypes.sizeof(_GUITHREADINFO)
    if not _user32.GetGUIThreadInfo(tid, ctypes.byref(info)):
        return None
    return int(info.hwndFocus) if info.hwndFocus else None


def get_text_fast(hwnd: int) -> str:
    length = get_text_length_fast(hwnd)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 2)
    _user32.SendMessageW(hwnd, _WM_GETTEXT, len(buf), ctypes.cast(buf, ctypes.c_void_p))
    return buf.value


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def warn_if_not_admin():
    if not is_admin():
        print(
            "\n[경고] 관리자 권한이 아닙니다. 케이본드(KBondMessenger.exe)가 관리자\n"
            "권한으로 실행 중이면(2026-09-04 실사용 시 확인됨), 마우스/키보드 입력\n"
            "시뮬레이션이 'Not enough rights ... run as Administrator' 오류로 실패합니다.\n"
            "PowerShell을 '관리자 권한으로 실행'한 뒤 이 스크립트를 다시 실행하세요.\n"
        )


def build_reaction_text(bond: str, quote: str) -> str:
    """리액션 문구 생성 — 5.5 사양: 종목·호가만, 방향 생략, 공백 구분."""
    return "%s %s %s" % (bond, quote, REACTION_SUFFIX)


def parse_quote_message(msg: str):
    """자유 텍스트 채팅 메시지 한 줄에서 (bond, quote, direction)을 추출.
    매칭 안 되면 None. 여러 개 매칭되면 첫 번째만 사용(복합 메시지는 1차 버전에서 미지원)."""
    m = MSG_QUOTE_RE.search(msg)
    if not m:
        return None
    return m.group("bond"), m.group("quote"), m.group("dir")


def parse_quote_full(msg: str):
    """parse_quote_message의 확장판 — 수량까지 dict로 반환. 방향은 '+'/'-'로 정규화.
    {"bond", "quote", "sign", "qty"(없으면 None)} 또는 None."""
    m = MSG_QUOTE_RE.search(msg)
    if not m:
        return None
    d = m.group("dir")
    sign = "+" if d in ("+", "사자") else "-"
    quote = re.sub(r"\s+", " ", m.group("quote")).replace(" 세트", "세트")
    return {"bond": m.group("bond"), "quote": quote, "sign": sign, "qty": m.group("qty")}


def strip_signature(msg: str) -> str:
    return SIGNATURE_TAIL_RE.sub("", msg)


def get_new_suffix(old_text: str, new_text: str, log=print, marker_len: int = 200) -> str:
    """old_text 이후에 새로 추가된 부분을 추출(이력 컨트롤은 뒤에 덧붙는 구조)."""
    if not old_text:
        return ""
    if new_text.startswith(old_text):
        return new_text[len(old_text):]
    marker = old_text[-marker_len:]
    idx = new_text.find(marker)
    if idx != -1:
        return new_text[idx + len(marker):]
    log("[경고] 이전 위치를 찾지 못함(이력 컨트롤이 새로고침된 것으로 보임) — 이번 폴링은 건너뜀")
    return ""


_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.CreateMutexW.restype = wintypes.HANDLE
_kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
_ERROR_ALREADY_EXISTS = 183
_instance_mutexes = []  # 프로세스가 살아있는 동안 핸들을 유지해야 뮤텍스가 유지됨


def ensure_single_instance(name: str) -> bool:
    """같은 이름의 프로그램이 이미 실행 중이면 False.
    2026-12-14: 구버전 watcher가 안 꺼진 채 신버전이 또 실행돼 같은 메시지에 두 번
    반응한 사고가 실제로 있었음(로그로 확인) — 1:N 전달기에서 이러면 상대방 전원에게
    중복 전송되므로 원천 차단."""
    h = _kernel32.CreateMutexW(None, False, "Local\\kbond_%s" % name)
    already = ctypes.get_last_error() == _ERROR_ALREADY_EXISTS
    _instance_mutexes.append(h)
    return not already


def find_room_window(title: str):
    """제목으로 케이본드 대화방 창을 찾음. hwnd는 실행마다 바뀌므로 매번 탐색."""
    try:
        win = Desktop(backend="win32").window(title=title)
        win.wait("exists", timeout=3)
        return win
    except (ElementNotFoundError, TimeoutError, _PwaTimeoutError) as e:
        raise RuntimeError("대화방 창을 찾을 수 없습니다: %r (%s)" % (title, e))


def find_compose_box(room_window, class_name: str = "TRxRichEdit"):
    """대화방 창의 자식 컨트롤 중 입력창(compose box)을 찾음.

    2026-09-04 조사 기준: 세로 위치(rectangle.top)가 가장 아래인 TRxRichEdit이
    입력창일 확률이 높음(메시지 이력은 TJvRichEdit, 입력창은 TRxRichEdit).
    2026-12-14: '1:N 대화' 창(TfrmMultiChat)은 입력창이 TRichEdit임 — class_name으로 지정.
    """
    candidates = room_window.descendants(class_name=class_name)
    candidates = [c for c in candidates if c.is_visible()]
    if not candidates:
        raise RuntimeError("입력창(%s)을 찾지 못했습니다." % class_name)
    candidates.sort(key=lambda c: c.rectangle().top)
    return candidates[-1]


def find_history_box(room_window):
    """메시지 이력 표시 컨트롤(TJvRichEdit)을 찾음 — 감지(읽기) 전용."""
    candidates = room_window.descendants(class_name="TJvRichEdit")
    candidates = [c for c in candidates if c.is_visible()]
    if not candidates:
        raise RuntimeError("이력창(TJvRichEdit)을 찾지 못했습니다.")
    # 가장 큰 영역(면적)을 가진 것을 이력창으로 추정
    candidates.sort(key=lambda c: -_area(c.rectangle()))
    return candidates[0]


def _area(rect):
    return max(0, rect.right - rect.left) * max(0, rect.bottom - rect.top)


def send_reaction(bond: str, quote: str, room_title: str = SOLO_ROOM_TITLE, log=print, box=None):
    """방향 없이 '{종목} {호가} ㅎㅈ' 문구를 room_title 방에 전송.

    box를 미리 찾아서 넘기면(권장 — kbond_watcher.py처럼 반복 호출하는 경우) 매번
    창을 새로 찾는 과정(체감 지연의 상당 부분을 차지함, 2026-09-04 확인)을 건너뜀.
    """
    text = build_reaction_text(bond, quote)
    log("전송할 문구: %r  (대화방: %s)" % (text, room_title))

    t0 = time.perf_counter()
    if box is None:
        room = find_room_window(room_title)
        box = find_compose_box(room)
    t1 = time.perf_counter()

    already_focused = get_focused_hwnd() == box.handle
    if already_focused:
        pass  # 이미 그 입력창에 커서가 있음 — 클릭 생략(사용자 제안, 2026-09-04)
    else:
        box.click_input()
    t2 = time.perf_counter()
    box.type_keys(text + "{ENTER}", with_spaces=True, pause=0.01)
    t3 = time.perf_counter()

    log("전송 완료(추정) — 창탐색=%dms 클릭=%s%dms 타이핑=%dms (합계=%dms)" % (
        (t1 - t0) * 1000,
        "생략(이미포커스) " if already_focused else "",
        (t2 - t1) * 1000, (t3 - t2) * 1000, (t3 - t0) * 1000
    ))
    return text
