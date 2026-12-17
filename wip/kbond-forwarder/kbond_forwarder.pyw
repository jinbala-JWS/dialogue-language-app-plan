# -*- coding: utf-8 -*-
"""
케이본드 호가 전달기 — v0.4 (파일 하나, wip: 실제 전송 경로는 사용자 PC에서 확인 중)

더블클릭하면 관리자 권한으로 다시 뜬 뒤(UAC '예' 1회) 제어창이 열림.
- '[채권] 블커본드'에서 국고채·통안채·회사채 호가를, '[채권] 막무가내'·'[채권] 레드본드'에서 회사채 호가를 실시간으로 읽음
  (2026-12-16: 공사·특은·은행채는 블커본드에도 올라와서 두 방을 같이 봄. 같은 호가는 국고·통안 60초, 회사채 30초 안에 한 번만 보냄).
- 받는 사람마다 체크해둔 종목/회사채 조건에 맞는 것만 그 사람과의 1:1 대화창(또는 지정한 방)에 보냄.

화면
- 맨 위: 전송 ON/OFF(시작은 항상 OFF — OFF면 "누구에게 무엇을 보냈을지"만 로그).
- 왼쪽: 받는 사람. [추가]는 지금 열려 있는 케이본드 1:1 창/방 중에서 고름. ●받기 켜짐 ○꺼짐.
  "(창 닫힘)"이면 그 사람 1:1 창을 열어둬야 보낼 수 있음.
- 오른쪽 위: 국고채·통안채 체크박스. 목록 = 케이본드 종목마스터(msgissbondmast.txt, 매일 아침 갱신)의
  만기 안 된 국고채 + 별칭(통당, 국당, 국전…). 새로 추가한 사람은 전부 해제 상태로 시작(사용자 결정).
- 오른쪽 아래: 회사채 구분표. 공사채(전체/RW 제로/발전자회사) · 특은채 · 은행채 · 여전채(전체/카드/캐피탈) · 조건부자본증권,
  그리고 일반채권이 아닌 단기물 전단채 · CP · CD · 예담(각각 따로. 다른 줄과 "전부 보냄"에는 안 섞임).
  줄을 체크하면 받고, 만기("28.1"~"28.6", 한쪽만 써도 됨)·등급·발행사 칸을 채우면 그만큼 좁혀짐.
  한 줄 안은 모두 만족(AND), 여러 줄은 하나라도 맞으면(OR). 발행사 칸은 줄임말도 알아봄(국민카드 = 국카).
  제외 칸: 회사 이름(줄임말 포함)이나 구분(발전자회사, RW 제로, 카드…), 호가에 적힌 말(지주보증, FRN…)을 쉼표로. 걸리면 그 줄로는 안 보냄.
- 표 바로 아래: 만기를 적은 조건으로 나가는 같은 호가(종목+방향+호가)를 얼마마다 한 번 보낼지(사람마다, 기본 30분). 호가가 바뀌면 바로 보냄.
- 그 아래 추가 조건: 표로 안 되는 것(일반 회사채 등)을 말하듯이 입력. "28년 3월 만기 한화", "27.1~28.6 롯데 A+ 이상", "AA-, A+".
  여기의 발행사는 글자 그대로 비교함.
  등급은 호가에 적힌 것이 먼저, 안 적혀 있으면 인포맥스 등급(kbond_ratings.csv, update_ratings.py로 갱신).
  그래도 모르면 기본은 안 보냄 — "등급을 알 수 없는 호가도 보냄" 체크 시 보냄.
- 맨 아래: 로그. 설정은 같은 폴더 kbond_forwarder_settings.json에 자동 저장(받는 사람 이름이 들어가 git에 안 올림).

보내는 형태 (2026-12-14 사용자 확정, 메시지 하나는 하나로만 분류):
  1) 거래(ㅎㅈ)       "26-8 625- 자툴 ㅎㅈ"         -> "26-8 625 거래"
  2) 교체(호가 있음)  "통당 775 팔고 구통 76 사자"   -> "통당 775- 구통 76+ 교체"
  3) 단일 호가        "26-8 625 팔자 20억"           -> "26-8 625- 20억"   세트/셋/숫자 두 개(1bp 이내) -> "625 63세트-"
  4) 상대가격         "23-10 +2원팔자"               -> "23-10 +2원 팔자"
  5) 스프레드 교체    원문 그대로
  6) 회사채           "28.7.24(월) 케이비캐피탈587-1 민 4.806% (끝.62, AA-) 팔자 +2원 100억" (2026-12-16 사용자 확정)
                      등급이 안 적힌 호가는 인포맥스 등급을 넣음(공사채·특은채·은행채는 안 넣음).
                      다 알아듣지 못하면 원문에서 수수료 표시(수반, 수10)만 빼고 보냄. 화면의 "양식 맞춰 보냄"으로 끔.
  공통: 원 발신 딜러 서명([..] (..) <..>)은 뺌.

안전장치: 한 사람에게 1분에 60건을 넘기면 그 사람만 멈춤 / 감시 방에는 절대 안 보냄 / 중복 실행 차단 / 같은 사람에게 같은 내용은 60초(회사채 30초, 만기 지정 조건은 고른 시간) 내 1번 /
입력창에 쓰던 글 있으면 보류 / Enter 전에 입력창을 다시 읽어 확인 / type_keys 특수문자 이스케이프 /
화면 잠금 중 실패는 보류로 기록.
전송 뒤 케이본드가 커서를 그 창으로 가져가면 원래 치던 자리로 되돌림(설정 restore_focus=false로 끔).

개발용(콘솔): python kbond_forwarder.pyw --selftest | --replay 300 | --gui-smoke 3 --no-elevate
"""

import argparse
import csv
import ctypes
import datetime
import json
import os
import re
import sys
import threading
import time
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS_PATH = os.path.join(HERE, "kbond_forwarder_settings.json")
LEGACY_LIST_PATH = os.path.join(HERE, "forward_bonds.txt")
LOG_PATH = os.path.join(HERE, "kbond_forwarder.log")
MASTER_PATH = r"C:\KBond\KBondMessenger\data\msgissbondmast.txt"

# 감시할 방과 그 방에서 가져올 것: "국고" = 국고채·통안채(회사채 제외), "회사채" = 회사채만, "전체"
# 블커본드는 전부(2026-12-16 사용자: "공사, 특은, 은행채들은 블커본드 방에도 올라온다"). 두 방에 같이 올라온 것은 중복 방지로 한 번만.
DEFAULT_SOURCES = [{"room": "[채권] 블커본드", "take": "전체"}, {"room": "[채권] 막무가내", "take": "회사채"},
                   {"room": "[채권] 레드본드", "take": "회사채"}]
DEFAULT_TEST_ROOM = "[채권] Test"
BOND_ALIASES = ["구구통", "구삼통", "통당", "구통", "삼통", "통딱", "국딱", "국당", "국전"]  # 긴 이름 먼저. 국당·국전은 2026-12-16 추가
POLL_MS = 300
DEDUP_SEC = 60
DEDUP_CORP_SEC = 30  # 회사채(크레딧)는 보내는 문구가 같으면 30초(2026-12-16 사용자)
REPEAT_MIN = 30  # 만기를 지정한 조건으로 나가는 회사채: 같은 호가는 이 시간(분)에 한 번, 호가가 바뀌면 바로(2026-12-16 사용자). 사람마다 고름
REPEAT_CHOICES = [(0, "30초"), (10, "10분"), (30, "30분"), (60, "1시간")]
# 받는 사람 한 명에게 1분에 이보다 많이 보내려 하면 그 사람만 멈춤 (설정 max_sends_per_min으로 조정)
# 처음엔 전체 합쳐 30건에 전송 OFF였는데, 받는 사람이 늘면서 정상적인 양에도 자주 꺼져서 바꿈(2026-12-16 사용자 승인).
MAX_SENDS_PER_MIN = 60
# 2026-12-14 사고: '1:N 대화' 창을 받는 사람으로 추가 → 1:N에 체크된 ~12명에게 5건씩 실제로 나감.
# 그 뒤 1:N 창을 막았다가, 2026-12-15 사용자가 직접 요청해서 다시 허용. 대신 추가할 때 확인창(기본값 '아니오')을
# 거치고, 같은 이름의 창이 여러 개 열려 있으면(1:N 창 두 개가 모두 '1:N 대화' 등) 어느 쪽인지 모르므로 보내지 않음.
BLOCKED_KINDS = set()
OLD_MSG_SEC = 120  # 올라온 지 이보다 오래된 글은 안 보냄(2026-12-16 사고: 2시간치 옛 호가가 한꺼번에 나감)
# 1:N에 연달아 보내면 케이본드가 받는 사람 수만큼 줄을 찍음(2026-12-16 실측: 0.2초 안이면 45건 중 22건, 1초 넘게 띄우면 572건 중 0건)
MULTI_GAP_SEC = 1.2
MULTI_WAIT_MAX_SEC = 20  # 차례를 기다리다 이만큼 늦은 호가는 버림
MAX_KEEP_CHARS = 20000
REATTACH_EVERY_SEC = 5
CHAT_CLASSES = {"TfrmDccChat": "1:1", "TfrmDetach": "방", "TfrmMultiChat": "1:N"}


# ════════════════════════════════════════════════════════════════════
#  Win32
# ════════════════════════════════════════════════════════════════════
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)

user32.SendMessageW.restype = ctypes.c_long
user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
kernel32.CreateMutexW.restype = wintypes.HANDLE
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
shell32.ShellExecuteW.restype = ctypes.c_void_p
shell32.ShellExecuteW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR,
                                  wintypes.LPCWSTR, ctypes.c_int]
_WM_GETTEXTLENGTH, _WM_GETTEXT = 0x000E, 0x000D


class _GUITHREADINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD), ("hwndActive", wintypes.HWND),
                ("hwndFocus", wintypes.HWND), ("hwndCapture", wintypes.HWND), ("hwndMenuOwner", wintypes.HWND),
                ("hwndMoveSize", wintypes.HWND), ("hwndCaret", wintypes.HWND), ("rcCaret", wintypes.RECT)]


user32.GetGUIThreadInfo.restype = wintypes.BOOL
user32.GetGUIThreadInfo.argtypes = [wintypes.DWORD, ctypes.POINTER(_GUITHREADINFO)]


def message_box(text, title="케이본드 호가 전달기"):
    user32.MessageBoxW(None, text, title, 0x40)


def is_admin():
    try:
        return bool(shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin(argv):
    params = " ".join('"%s"' % a for a in [os.path.abspath(__file__)] + argv)
    rc = shell32.ShellExecuteW(None, "runas", sys.executable, params, HERE, 1)
    return (rc or 0) > 32


_mutexes = []


def ensure_single_instance():
    h = kernel32.CreateMutexW(None, False, "Local\\kbond_forwarder")
    already = ctypes.get_last_error() == 183
    _mutexes.append(h)
    return not already


def get_text_length(hwnd):
    return user32.SendMessageW(hwnd, _WM_GETTEXTLENGTH, 0, None)


def get_text(hwnd):
    n = get_text_length(hwnd)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)  # n글자까지만. n + 2였을 때, 길이를 잰 직후 새 글이 붙으면 그 글의 첫 글자가 딸려 왔음(2026-12-17)
    user32.SendMessageW(hwnd, _WM_GETTEXT, len(buf), ctypes.cast(buf, ctypes.c_void_p))
    return buf.value


user32.PostMessageW.restype = wintypes.BOOL
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_WM_SETTEXT, _WM_KEYDOWN, _WM_KEYUP, _VK_RETURN = 0x000C, 0x0100, 0x0101, 0x0D


def set_text(hwnd, text):
    buf = ctypes.create_unicode_buffer(text)
    return user32.SendMessageW(hwnd, _WM_SETTEXT, 0, ctypes.cast(buf, ctypes.c_void_p))


def post_enter(hwnd):
    """그 컨트롤의 메시지 큐에 Enter를 직접 넣음(포커스 불필요). 앱 쪽 TranslateMessage가 WM_CHAR도 만들어줌."""
    user32.PostMessageW(hwnd, _WM_KEYDOWN, _VK_RETURN, 0x001C0001)
    user32.PostMessageW(hwnd, _WM_KEYUP, _VK_RETURN, 0xC01C0001)


def get_focused_hwnd():
    fg = user32.GetForegroundWindow()
    if not fg:
        return None
    info = _GUITHREADINFO()
    info.cbSize = ctypes.sizeof(_GUITHREADINFO)
    if not user32.GetGUIThreadInfo(user32.GetWindowThreadProcessId(fg, None), ctypes.byref(info)):
        return None
    return int(info.hwndFocus) if info.hwndFocus else None


# ── 전송 뒤 커서 되돌리기 ──
# 2026-12-15 실측: 백그라운드로 보내도 케이본드가 전송 처리를 마치고(로그 0.2~0.4초 뒤) 스스로 그 창을 앞으로 띄우고
# 입력창에 커서를 둠 -> 사용자가 다른 창에 치던 글이 끊김. 케이본드 내부 동작이라 막지는 못하고, 옮겨간 즉시 되돌림.
user32.GetAncestor.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.WindowFromPoint.restype = wintypes.HWND
user32.WindowFromPoint.argtypes = [wintypes.POINT]
user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.SetFocus.restype = wintypes.HWND
user32.SetFocus.argtypes = [wintypes.HWND]
user32.IsWindow.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsHungAppWindow.argtypes = [wintypes.HWND]
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
kernel32.GetCurrentThreadId.restype = wintypes.DWORD
# 작업표시줄·Alt+Tab 화면 등: 여기 있다가 창이 바뀌면 사용자가 직접 옮긴 것
_SHELL_CLASSES = {"Shell_TrayWnd", "Shell_SecondaryTrayWnd", "XamlExplorerHostIslandWindow", "MultitaskingViewFrame",
                  "TaskListThumbnailWnd", "ForegroundStaging"}


def root_of(hwnd):
    return (user32.GetAncestor(hwnd, 2) or None) if hwnd else None


def get_user_place():
    """지금 사용자가 있는 곳 -> (맨 앞 창, 커서가 있는 칸 또는 None)"""
    fg = root_of(user32.GetForegroundWindow())
    f = get_focused_hwnd()
    return (fg, f if f and root_of(f) == fg else None)


def is_shell_window(hwnd):
    buf = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(hwnd, buf, 64)
    return buf.value in _SHELL_CLASSES


def user_switch_target():
    """방금 사용자가 마우스로 누른 창. Alt+Tab 중이면 "any", 아무것도 아니면 None."""
    if any([user32.GetAsyncKeyState(k) for k in (0x01, 0x02)]):  # 왼쪽/오른쪽 버튼(직전 확인 뒤로 눌린 적 포함)
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        return root_of(user32.WindowFromPoint(pt))
    if user32.GetAsyncKeyState(0xA4) & 0x8000 and user32.GetAsyncKeyState(0x09):
        return "any"
    return None


def restore_place(place):
    """(창, 칸)으로 커서를 되돌림. 성공하면 True."""
    home, focus = place
    if not user32.IsWindow(home) or user32.IsIconic(home):
        return False
    fg = user32.GetForegroundWindow()
    if not fg or user32.IsHungAppWindow(fg) or user32.IsHungAppWindow(home):
        return False
    me = kernel32.GetCurrentThreadId()
    fg_tid = user32.GetWindowThreadProcessId(fg, None)
    attached = fg_tid != me and user32.AttachThreadInput(me, fg_tid, True)
    try:
        user32.SetForegroundWindow(home)
        # 케이본드 안의 다른 대화창이었으면 치던 칸까지 되돌림. 다른 프로그램은 자기 커서 자리를 스스로 기억함.
        if focus and user32.GetWindowThreadProcessId(home, None) == fg_tid and user32.IsWindow(focus):
            user32.SetFocus(focus)
    finally:
        if attached:
            user32.AttachThreadInput(me, fg_tid, False)
    return root_of(user32.GetForegroundWindow()) == home


class FocusGuard:
    """보낸 창으로 커서가 저절로 옮겨가면 원래 자리로 되돌림. 사용자가 직접 그 창을 누르거나 Alt+Tab으로 간 건 그대로 둠."""
    WATCH_SEC = 1.2
    MAX_RESTORES = 6

    def __init__(self):
        self._lock = threading.Lock()
        self._thread = None
        self._targets = {}  # 보낸 창 -> 감시 끝나는 시각
        self._home = None
        self._restores = 0
        self._switch = (None, 0.0)
        self._msgs = []

    def capture(self):
        """보내기 직전 사용자의 자리. 앞 전송이 커서를 막 가져간 참이면 그 전의 자리를 씀."""
        place = get_user_place()
        with self._lock:
            if self._targets and self._home and place[0] in self._targets and place[0] != self._home[0]:
                return self._home
        return place

    def watch(self, compose, place, start_thread=True):
        target = root_of(compose)
        if not target or not place[0]:
            return
        with self._lock:
            user_switch_target()  # 이전에 눌린 기록 비우기(키 입력 방식의 자동 클릭 포함)
            self._targets[target] = time.time() + self.WATCH_SEC
            self._home = place
            self._restores = 0
            if start_thread and (self._thread is None or not self._thread.is_alive()):
                self._thread = threading.Thread(target=self._run, daemon=True)
                self._thread.start()

    def _run(self):
        while True:
            with self._lock:
                try:
                    alive = self.step()
                except Exception as e:
                    self._msgs.append("[커서] 되돌리기 오류: %s" % e)
                    self._targets, alive = {}, False
                if not alive:
                    self._thread = None
                    return
            time.sleep(0.003)

    def step(self):
        now = time.time()
        self._targets = {h: t for h, t in self._targets.items() if t > now}
        if not self._targets:
            return False
        place = get_user_place()
        sw = user_switch_target()
        if sw:
            self._switch = (sw, now)
        fg, home = place[0], self._home
        if not fg or fg == home[0]:
            if fg and place[1]:
                self._home = place
            return True
        by_user = self._switch[0] in ("any", fg) and now - self._switch[1] < 1.0
        if fg not in self._targets or by_user or is_shell_window(home[0]) or self._restores >= self.MAX_RESTORES:
            self._home = place  # 사용자가 옮긴 자리 -> 새 기준
            return True
        self._restores += 1
        if restore_place(home):
            self._msgs.append("[커서] 전송 뒤 옮겨간 커서를 원래 자리로 되돌림")
        elif self._restores == self.MAX_RESTORES:
            self._msgs.append("[커서] 커서를 원래 자리로 되돌리지 못함")
        return True

    def drain(self):
        with self._lock:
            out, self._msgs = self._msgs, []
        return out


def _win32gui():
    import win32gui
    return win32gui


def list_chat_windows():
    wg = _win32gui()
    out = []

    def cb(h, _):
        cls = wg.GetClassName(h)
        if cls in CHAT_CLASSES and wg.IsWindowVisible(h):
            t = wg.GetWindowText(h)
            if t:
                out.append((h, t, CHAT_CLASSES[cls]))
        return True

    wg.EnumWindows(cb, None)
    return out


def find_chat_window(title):
    return next((h for h, t, _ in list_chat_windows() if t == title), None)


def find_chat_window_kind(title):
    return next(((h, k) for h, t, k in list_chat_windows() if t == title), (None, None))


def count_chat_windows(title):
    return sum(1 for _, t, _ in list_chat_windows() if t == title)


def _visible_children(hwnd, classes):
    wg = _win32gui()
    kids = []
    wg.EnumChildWindows(hwnd, lambda c, _: kids.append(c) or True, None)
    return [(c, wg.GetWindowRect(c)) for c in kids if wg.GetClassName(c) in classes and wg.IsWindowVisible(c)]


def find_history_control(hwnd):
    kids = _visible_children(hwnd, {"TJvRichEdit"})
    if not kids:
        raise RuntimeError("대화 이력 컨트롤을 못 찾음")
    return max(kids, key=lambda k: (k[1][2] - k[1][0]) * (k[1][3] - k[1][1]))[0]


def find_compose_control(hwnd):
    """입력창 = 보이는 TRichEdit/TRxRichEdit 중 가장 아래 것(1:1·1:N=TRichEdit, 방=TRxRichEdit, 2026-12-14 실측)."""
    kids = _visible_children(hwnd, {"TRichEdit", "TRxRichEdit"})
    if not kids:
        raise RuntimeError("입력창을 못 찾음")
    return max(kids, key=lambda k: k[1][1])[0]


# ════════════════════════════════════════════════════════════════════
#  국고채 목록(케이본드 종목마스터)
# ════════════════════════════════════════════════════════════════════
def msb_label(y, m, d):
    """통안채 만기 표기 통일: (27, 7, 2) -> '27.7.2통' (사용자 표기, 2026-12-14)"""
    return "%d.%d.%d통" % (int(y), int(m), int(d))


def load_master(path=MASTER_PATH):
    """종목마스터 -> {"ktb": 만기 안 된 국고채 코드 ['10-7', ...], "msb": 만기 안 된 통안채 ['26.12.15통', ...]}"""
    today = datetime.date.today().isoformat()
    ktb, msb = set(), set()
    try:
        with open(path, encoding="cp949", errors="replace") as f:
            for line in f:
                r = line.split("|")
                if len(r) <= 3 or r[3].strip() < today:
                    continue
                if r[1].startswith("국고"):
                    m = re.search(r"\((\d{2}-\d{1,2})\)", r[1])
                    if m:
                        ktb.add(m.group(1))
                elif r[1].startswith("통화안정"):
                    y, mo, d = r[3].strip().split("-")
                    msb.add(((int(y), int(mo), int(d)), msb_label(y[2:], mo, d)))
    except OSError:
        return {"ktb": [], "msb": []}
    return {"ktb": sorted(ktb, key=lambda c: tuple(int(x) for x in c.split("-"))),
            "msb": [label for _, label in sorted(msb)]}


_KTB_TOKEN_RE = re.compile(r"^(\d{2})-0*(\d{1,2})$")
_MSB_TOKEN_RE = re.compile(r"^(?:통안)?(\d{2})[.\-/](\d{1,2})[.\-/](\d{1,2})(?:통안?)?$")


def resolve_bond_tokens(text, universe):
    """종목 입력칸(2026-12-15 사용자: "26-5 이렇게 치면 26-5 종목 체크") -> (찾은 종목, 못 찾은 입력).
    공백·쉼표로 여러 개: '26-5 25-10 통당 27.7.2통'. '26-05', '27.7.2', '통안 27.7.2'도 받음."""
    uni = set(universe)
    text = re.sub(r"통안\s+(?=\d)", "통안", text)  # '통안 27.7.2' -> 한 덩어리
    found, unknown = [], []
    for tok in re.split(r"[\s,;]+", text.strip()):
        if not tok:
            continue
        cand = tok
        m = _KTB_TOKEN_RE.match(tok)
        if m:
            cand = "%s-%d" % (m.group(1), int(m.group(2)))
        else:
            m = _MSB_TOKEN_RE.match(tok)
            if m:
                cand = msb_label(*m.groups())
        if cand in uni:
            if cand not in found:
                found.append(cand)
        else:
            unknown.append(tok)
    return found, unknown


# ════════════════════════════════════════════════════════════════════
#  메시지 분류
# ════════════════════════════════════════════════════════════════════
HEADER_RE = re.compile(r"^(?P<sender>.+?)\s*\((?P<time>\d{2}:\d{2}:\d{2})\)\s*:\s*(?P<msg>.*)$")
SYSTEM_LINE_RE = re.compile(r"님이 (입장|퇴장)")
# 메시지 맨 끝 괄호 묶음 하나(안에 괄호가 한 번 더 있어도 됨: "[A증권 솔루션 (02-000-0000)]")
TAIL_GROUP_RE = re.compile(r"\s*(?:[\[(](?:[^\[\]()]|[\[(][^\[\]()]*[\])])*[\])]|<[^<>]*>)\s*$")
SIG_PHONE_RE = re.compile(r"(?:(?<![\d.])|(?<=[A-Za-z]\.))\d{3,4}\s?[-.)~ ]\s?\d{3,4}(?![\d.%억])|[☎☏]")
SIG_LEFT_RE = re.compile(r"(?<![\d.])\d{3,4}\s?[-.)~]\s?\d{4}(?!\d)|[☎☏]")  # 보내기 직전 확인용: 전화번호가 남아 있으면 안 보냄
SIG_FIRM_RE = re.compile(r"증권|FICC|채권|솔루션|본부|팀\s*[\])>]?$|bgc|KIDB|IBKS", re.I)


def strip_signature(body):
    """맨 끝의 딜러 서명(회사·전화번호)을 뗌. 2026-12-15: 괄호가 겹친 서명과 서명 두 개가 연달아 붙은 메시지에서
    회사 이름이 남아 나갔음 -> 겹친 괄호 허용 + 반복. 서명으로 안 보이는 괄호("(민4.029 끝.13)")는 호가 정보라 남김."""
    body = body.strip()
    while True:
        m = TAIL_GROUP_RE.search(body)
        if not m:
            return body
        g = m.group(0).strip()
        # 번호 없는 회사 이름만 있는 서명은 짧은 것만 — "(A증권 사모사채 인수확약 / ...)"은 종목 정보(실데이터)
        firm_only = len(g) <= 17 and SIG_FIRM_RE.search(g) and not re.search(r"\d|보증|확약|인수", g)
        if not (g.startswith("<") or SIG_PHONE_RE.search(g) or firm_only):
            return body
        body = re.sub(r"[\s/|]+$", "", body[:m.start()])  # 서명 앞 구분용 "/"도 정리

# 통안채 만기 표기("28.3.3통", "27.7.2 통", "28.3.3 통안", "통안 27.7.9")를 "27.7.2통" 하나로 통일한 뒤 종목으로 다룸.
# "통영에코파워"처럼 "통" 뒤에 한글이 붙는 회사 이름은 제외(2026-12-14 실데이터).
MSB_MENTION_RE = re.compile(
    r"(?<![\d.])(?P<y>\d{2})\.(?P<m>\d{1,2})\.(?P<d>\d{1,2})(?![\d.])\s*(?:\([월화수목금토일]\))?\s*통안?(?![가-힣])"
    r"|통안\s*(?P<y2>\d{2})\.(?P<m2>\d{1,2})\.(?P<d2>\d{1,2})(?![\d.])")
MSB_LABEL_PAT = r"\d{2}\.\d{1,2}\.\d{1,2}통"
MSB_LABEL_RE = re.compile(r"(?<![\d.])" + MSB_LABEL_PAT)
MSB_DIR_RE = re.compile(r"사자|팔자|매도|매수|팔거나|사거나|팝니다|삽니다|교체|[+\-]")


def canonicalize_msb(msg):
    def rep(m):
        if m.group("y"):
            return " " + msb_label(m.group("y"), m.group("m"), m.group("d")) + " "
        return " " + msb_label(m.group("y2"), m.group("m2"), m.group("d2")) + " "
    return MSB_MENTION_RE.sub(rep, msg)


BOND_PAT = MSB_LABEL_PAT + r"|\d{2}-\d{1,2}|" + "|".join(a + "(?![전력])" if a == "국전" else a for a in BOND_ALIASES)  # "한국전력", "국전전"은 국전이 아님
_NB = r"(?<![0-9A-Za-z가-힣\-./])"
_Q = r"(?P<q1>\d{2,3})(?:(?:\s*/\s*|\s+)(?P<q2>\d{2,3}))?"
LEG_RE = re.compile(
    _NB + r"(?P<bond>" + BOND_PAT + r")\s+" + _Q + r"\s*(?:세트|셋)?\s*"
    r"(?P<dir>[+\-]|사자|팔자|사고|팔고|사는|파는)(?!\d)"
    r"(?:\s+(?P<qty>\d{1,4})(?![\d.\-])\s*억?)?")
TRADE_RE = re.compile(_NB + r"(?P<bond>" + BOND_PAT + r")\s+" + _Q + r"(?!\d)")
REL_RE = re.compile(_NB + r"(?P<bond>" + BOND_PAT + r")\s*(?P<adj>[+\-]\d+(?:\.\d+)?)\s*원\s*(?P<dir>사자|팔자)")
BOND_TOKEN_RE = re.compile(_NB + r"(?P<bond>" + BOND_PAT + r")(?![\d가-힣])")
# 회사채: 만기일("27.6.25", "28 05 12", "10/1") + 방향 표시. 2026-12-14 막무가내 실데이터로 "팔거나",
# "교체", 끝의 "-"/"+", 띄어쓴 날짜까지 넓힘.
MSG_DATE_RE = re.compile(r"(?<![\d.])(?P<y>\d{2})\.(?P<m>\d{1,2})\.\d{1,2}(?!\d)"
                         r"|(?<!\d)(?<!\d\s)(?P<y2>\d{2}) (?P<m2>\d{2}) \d{2}(?!\s?\d)")
MD_DATE_RE = re.compile(r"(?<![\d/\-])\d{1,2}/\d{1,2}(?![\d/\-])")  # "18-10/25-10 사자"(국고채 종목 나열)는 날짜가 아님
CORP_DIR_RE = re.compile(r"사자|팔자|매도|매수|팔거나|사거나|교체|[+\-]$")
SHORT_DIR_RE = re.compile(CORP_DIR_RE.pattern + r"|추팔|추사")
# 호가를 묻는 글(2026-12-16 사용자: "매수 있나요? 호가 있나요? 이런거는 안보내도록"). "이자있음", "100억 있습니다"는 아님
ASK_RE = re.compile(r"[있잇계]\s?(?:나|냐|니\?|으|을까|실까|신가|는가|는지|습니까|어요|세요)|(?:사자|팔자|매수|매도|호가|반대|가격|물량)\s*[?？]"
                    r"|(?:찾|구)(?:습니다|아요|아여|합니다|해요)|(?:나|까|가)[요여]\s*[?？~!.]*$")
CONFIRM_MARK = "ㅎㅈ"
_SIGN = {"+": "+", "사자": "+", "사고": "+", "사는": "+", "-": "-", "팔자": "-", "팔고": "-", "파는": "-"}
_SWITCH_ONLY = {"사고", "사는", "팔고", "파는"}

RATING_ORDER = ["AAA", "AA+", "AA", "AA-", "A+", "A", "A-", "BBB+", "BBB", "BBB-", "BB+", "BB", "BB-"]
RATING_RE = re.compile(r"(?<![A-Za-z0-9])(AAA|AA[+\-0]?|A[+\-0]?|BBB[+\-0]?|BB[+\-0]?)(?![A-Za-z0-9])", re.I)


def norm_rating(s):
    s = s.upper()
    return s[:-1] if s.endswith("0") else s


def corp_attrs(msg):
    """회사채 메시지 -> {"ym": (2028, 3) 또는 None, "rating": "AA-" 또는 None}"""
    if short_types(msg):
        return {"ym": short_ym(msg), "rating": None}  # A1·A2 같은 단기등급은 채권 등급과 다름
    ym = None
    m = MSG_DATE_RE.search(msg)
    if m:
        y, mo = (m.group("y"), m.group("m")) if m.group("y") else (m.group("y2"), m.group("m2"))
        if 1 <= int(mo) <= 12:
            ym = (2000 + int(y), int(mo))
    r = RATING_RE.search(msg)
    return {"ym": ym, "rating": norm_rating(r.group(1)) if r else None}


# ════════════════════════════════════════════════════════════════════
#  회사채 양식 맞춤 (2026-12-16 사용자 확정)
#    "28.7.24(월) 케이비캐피탈587-1 민 4.806% (끝.62, AA-) 팔자"
#    = 날짜(요일) 종목명 민평 (끝전, 등급) 방향, 그 뒤에 호가("팔자 +2원 3.959%", "팔자 언더3", "팔자 민평"), 수량·비고("100억 동통").
#    같은 만기에 종목이 여럿이라 회차와 코드는 꼭 살림: "신한은행~EC8" -> "신한은행(~EC8)". 수수료 표시(수반, 수10, 총수0.1)는 뺌.
#  글자를 하나라도 못 알아듣거나, 결과의 숫자가 원문과 하나라도 다르면 None -> 원문 그대로 보냄.
# ════════════════════════════════════════════════════════════════════
_WD = "월화수목금토일"
_FMT_DATE = r"(?<![\d.])(\d{2})([. /])\s?(\d{1,2})\2\s?(\d{1,2})(?!\d)\.?"
_FMT_SKIP_RE = re.compile(r"교체|팔고|사고|유사|이내|거나|내외|(?<![A-Za-z])C[PD](?![A-Za-z]|\s?FRN)|[시씨]디|시피|전단채|관심", re.I)
_FMT_NAMES = [(re.compile(r"^(?:%s)(?![가-힣A-Za-z])" % a, re.I), b) for a, b in [
    (r"(?:KB|케이비)\s?(?:국민)?(?:카드|카)|국민카드|(?:KB|케이비)?\s?국카", "케이비국민카드"), (r"(?:KB|케이비)\s?캐(?:피탈)?", "케이비캐피탈"),
    (r"(?:IBK|아이비케이)\s?캐(?:피탈)?", "아이비케이캐피탈"), (r"(?:NH|엔에이치)?\s?농협?\s?캐(?:피탈)?", "엔에이치농협캐피탈"),
    (r"(?:BC|비씨)\s?(?:카드|카)", "비씨카드"), (r"(?:JB|제이비)\s?우리?\s?캐(?:피탈)?", "JB우리캐피탈"), (r"우금캐|우리금융캐", "우리금융캐피탈"),
    (r"한투캐|한국투자캐", "한국투자캐피탈"), (r"(?:iM|아이엠)\s?캐(?:피탈)?", "아이엠캐피탈"), (r"(?:BNK|비엔케이)\s?캐(?:피탈)?", "BNK캐피탈"),
    (r"메캐", "메리츠캐피탈"), (r"롯캐", "롯데캐피탈"), (r"현커", "현대커머셜"), (r"삼카", "삼성카드"), (r"현카", "현대카드"), (r"롯카", "롯데카드"),
    (r"우카", "우리카드"), (r"신카", "신한카드"), (r"하카", "하나카드")]]
_RATE0 = r"(?!A{1,3}0|BBB0|a{1,3}0|bbb0)"  # "AA0"을 코드로 보지 않게
_FMT_NAME_RE = re.compile(
    r"([가-힣]+제\d호|(?:[A-Za-z&\-]{1,8}\s?)?[가-힣][가-힣A-Za-z&]*|(?<![A-Za-z])(?:(?:SK|LG|LS|GS|CJ|KT|LH|HL)(?=\s?\d)|MBS(?![A-Za-z])))\s*"
    r"(제?\d{1,4}회\d{4}-\d{1,3}|제?\d{1,4}회?(?:-\d{1,4}){0,2}(?:\(\d-\d{1,2}\))?|" + _RATE0 + r"[A-Za-z]{1,2}\d{1,3})?(?![\d.%억])"
    r"((?:\s?\((?:\d-\d{1,2}|사|녹|지|할|변|후|은행|중앙회|지주보증|은행보증|HUG보증|변고정|FRN|녹색|지속|상|상/후|이)\))*)")
_FMT_NOTES = [(re.compile(a, re.I), b) for a, b in [
    (r"(?:변|FRN)\s?/?\s?고정|(?<=/)변(?=\s*\))", "변고정"), (r"CD\s?FRN", "CD FRN"), (r"(?<![A-Z])FRN", "FRN"), (r"이자\s?있음", "이자있음"),
    (r"(?<![가-힣])이표(?![가-힣])", "이표"), (r"(?<=\()할(?=\s?[,/])", "할인"), (r"ESG", "ESG"), (r"RW\s?A?\s?0%?", "RW0"), (r"자투리|자툴", "자투리"),
    (r"은행보증", "은행보증"), (r"HUG\s?보증", "HUG보증"), (r"지주보증", "지주보증"), (r"이자지급", "이자지급"),
    (r"동통", "동통"), (r"(?<![가-힣])동(?![가-힣])", "동"), (r"거래\s?후", "거래후"), (r"마지막", "마지막"), (r"추가", "추가")]]


_FEE = r"총?수수?료?\s?(?:반|(?:\d{1,2}|0?\.\d{1,2})전?(?!\d|\.\d|\s?억|\s?%))(?![가-힣])"
_FEE_RE = re.compile(r"\s*[(\[]\s*" + _FEE + r"\s*(?:[)\]]|$)|\s*[,/]?\s*(?<![가-힣])" + _FEE)


def strip_fee(t):
    """수수료 표시(수반, 수10, 수수10, 총수0.1)를 뺌. "(수)"(요일)나 "수10억"은 그대로."""
    return _collapse(_FEE_RE.sub(" ", t)).replace(" )", ")").replace(" ]", "]")


def tidy_corp(t):
    """회사채 호가를 보낼 문구로: 정해진 양식으로, 안 되면 원문에서 수수료 표시만 빼고"""
    return format_corp(t) or strip_fee(t)


def full_issuer(name):
    """'메리츠캐' -> '메리츠캐피탈', 'KB국카' -> '케이비국민카드'"""
    for rx, b in _FMT_NAMES:
        if rx.search(name):
            return rx.sub(b, name)
    return re.sub(r"(?<=[가-힣A-Za-z])캐$", "캐피탈", name)


def _fmt_numbers(t):
    """대조용: 문구 안의 숫자들. 0.5=.5, 끝92=끝.92, 등급 끝의 0과 'RW0'·'휴1'은 숫자로 안 침"""
    t = re.sub(_FMT_DATE, lambda m: " %d/%d/%d " % (int(m[1]), int(m[3]), int(m[4])), t)
    t = re.sub(r"(?<![A-Za-z0-9])(A{1,3}|BBB)0(?!\d)|RW\s?A?\s?0%?|휴\s?\d", " ", t, flags=re.I)
    t = re.sub(r"(?<=[가-힣])\.(?=\d\.\d)", " ", t)
    t = re.sub(r"\.{2,}(?=\d{2}(?![\d.]))", " .", t)
    t = re.sub(r"(끝\s?전?\s?[:.]?\s?)(?=\d\d?(?![\d.]))", r"끝 .", t)
    return sorted(re.sub(r"^0+(?=\.)", "", x) for x in re.findall(r"\d*\.\d+|\d+", t))


def fill_rating(t):
    """등급이 안 적힌 호가에 넣을 인포맥스 등급(2026-12-16 사용자). 공사채·특은채·은행채는 안 넣고, 확실하지 않으면 None."""
    if corp_sectors(t) & {"공사채 전체", "RW 제로", "발전자회사", "특은채", "은행채"}:
        return None
    return RATINGS.lookup(t)


def format_corp(t):
    return _format_corp(t)[0]


# 자주 나오는 오타·줄임(2026-12-16 실제 글, 같은 종목의 다른 글과 대조해 확인한 것만)
_FMT_FIXES = [(re.compile(a), b) for a, b in [
    (r"긑", "끝"), (r"休", "휴"), (r"(끝\s?전?)\s?[/.]\s+(?=\d)|(끝\s?전?)\s?/(?=\d)", r"\1\2."),       # "끝 . 91", "끝/5"
    (r"((?<![가-힣])민\s?평?\s?[.:~]?\s?)([2-6])(\d{3})(?![\d.])", r"\1\2.\3"),                        # "민3729"
    (r"((?<![가-힣])민\s?평?\s?[.:~]?\s?\d)(?:\.\.|/)(\d{3})(?!\d)", r"\1.\2"),                     # "민 3..587", "민 4/023"
    (r"((?<![가-힣])민\s?평?\s?[.:~]?\s?\d\.\d{3})\.(\d{1,2})(?!\d)", r"\1 .\2"),                   # "민3.991.7"
    (r"((?<![가-힣])민\s?평?\s?[.:~]?\s?\d\.\d{2,3}%?)(?:\s*,\s*|\s+)(\d{1,2})(?=\s*,?\s*(?:평일|[월화수목금토일](?![가-힣])|\)))", r"\1 .\2"),  # "민3.913 7 일"
    (r"(?<![가-힣])표(?:면?금?리)?\s?(?=\d\.\d+\s?%)", "쿠폰"), (r"(팔자|사자)동(?![가-힣])", r"\1 동"), (r"민평팔$", "민평팔자"),
    (r"파르나스\s호텔", "파르나스호텔"), (r"^\[?(?:자투리|자툴)\]?\s*(.+)$", r"\1 자투리"),
    (r"연휴\s?만기|(?<=[,\s])휴일(?=\))", "휴")]]
_FMT_SPREAD = r"(?:(?<![\dA-Za-z])\d{1,2}\s?M?\s?)?(?:CD|KOFR)(?:\s?91)?\s?\+\s?\d{1,3}(?:\.\d+)?(?![\d.])\s?(?:bps?|빕)?\s?(?:수준)?"


def _fix_typos(t):
    for rx, b in _FMT_FIXES:
        t = rx.sub(b, t)
    if not re.search(r"(?<![가-힣])민\s?평?\s?[.:~]*\s?\d", t):  # "한전(3.679 끝전 0.61)": 끝전 바로 앞 금리는 민평
        t = re.sub(r"(?<![\d.+\-원자더버~=])(?<![원자더버]\s)(\d\.\d{2,3}\s?%?\s*[,/]?\s*(?:끝|0?\.\d{1,2}(?!\d)))", r"민\1", t, count=1)
    return t


def _format_corp(t):
    """-> (정리한 문구 또는 None, 못 한 이유)"""
    t = _fix_typos(strip_fee(t))
    m = re.search(r"(?:팔자|사자)[^()]*?(\s*\(((?:[가-힣]+\s)?교체도?\s?가능)\)|\s+(교체도?\s?가능))$", t)  # "팔자 (교체가능)"
    if m:
        out, why = _format_one(t[:m.start(1)])
        out = out and out + " (%s)" % (m[2] or m[3])
    else:
        out, why = _format_swap(t) or _format_two_way(t) or _format_one(t)
    if out and _fmt_numbers(out) != _fmt_numbers(t):  # 마지막 안전장치
        return None, "숫자 대조 안 맞음: %s / %s" % (_fmt_numbers(t), _fmt_numbers(out))
    return out, why


def _format_swap(t):
    """예: "하나금융지주62-2 (…) 팔고 유사만기 사자", "… / 유사만기 발전채 교체": 앞 종목만 정리하고 뒤는 쓴 그대로"""
    m = re.search(r"\s*(?:팔자\s*)?(팔고|사고)[\s,]*(.*(?:팔자|사자|교체?).*)$", t)
    if m:
        verb, rest = m[1], m[2]
    else:
        m = re.search(r"[\s/]*((?:비슷|유사|동일)\s?만기.*교체.*)$", t)
        if not m:
            return None
        verb, rest = "/", m[1]
    if re.search(_FMT_DATE, rest):
        return None
    out, why = _format_one(t[:m.start()], side=verb)
    return (out + " " + rest if out else None), why


def _format_two_way(t):
    """예: "+1원 팔자 3.55% / -0.5원 사자 3.823%" -> "팔자 +1원 3.55% / 사자 -0.5원 3.823%" 로"""
    m = re.search(r"^(.*(?:팔자|사자|매도|매수)[^/]*?)\s*/{1,2}\s*([^/]*(?:팔자|사자|매도|매수)[^/(]*)(\([^()]*민[^()]*\))?\s*$", t)
    if not m:
        return None
    right, _ = _format_one("28.1.3 가나 " + m[2], rate=False)
    r = re.match(r"28\.1\.3\(월\) 가나 ((팔자|사자)(?: .*)?)$", right or "")
    left, why = _format_one(m[1] + " " + (m[3] or ""))
    if not r or not left or (" %s" % r[2]) in left:
        return None
    return left + " / " + r[1], why


def split_corp(t):
    """한 글에 종목이 여럿이면 종목별로 나눔. 전부 양식으로 정리되거나 단기물(원문대로)일 때만, 아니면 [t]."""
    dates = list(re.finditer(_FMT_DATE, t))
    if len(dates) < 2:
        return [t]
    if not re.search(r"[가-힣A-Za-z]", t[:dates[0].start()]):  # 날짜로 시작하는 글
        cuts = [m.start() for m in dates] + [len(t)]
        parts = [t[a:b] for a, b in zip(cuts, cuts[1:])]
    else:
        parts = re.split(r"(?<=팔자)\s+|(?<=사자)\s+|(?<=매도)\s+|(?<=매수)\s+", t)
    parts = [x.strip() for x in parts]
    return parts if len(parts) == len(dates) and all(format_corp(x) or (short_types(x) and SHORT_DIR_RE.search(x)) for x in parts) else [t]


def known_bond(t, day):
    """그 날 만기인 그 종목이 인포맥스 목록에 있는지 — 요일만 잘못 적은 글인지 확인용"""
    issuer, series = quote_issuer(t)
    return len(issuer) >= 2 and any((b[0] == issuer or (len(issuer) >= 4 and (b[0].endswith(issuer) or issuer.endswith(b[0]))))
                                    and (not series or b[1].split("-")[0] == series.split("-")[0]) for b in RATINGS.by_mat.get(day.isoformat(), []))


def _format_one(t, side=None, rate=True):
    fixed_side = side
    if len(re.findall(_FMT_DATE, t)) != 1:
        return None, "만기 0개/2개 이상"
    if short_types(t) or _FMT_SKIP_RE.search(re.sub(_FMT_SPREAD, " ", t, flags=re.I)):
        return None, "교체·CP 등"
    x = re.sub(r"^[.*\s]+", "", t)
    m = re.search(_FMT_DATE, x)
    try:
        day = datetime.date(2000 + int(m[1]), int(m[3]), int(m[4]))
    except ValueError:
        return None, "날짜 오류"
    x = x[:m.start()] + " ¦ " + x[m.end():]
    x = re.sub(r"\.{2,}(?=\d{2}(?![\d.]))", " .", x)  # "민4.034...55" = 끝.55
    x = re.sub(r"\.{2,}|…", " ", x)
    x = re.sub(r"(?<=[가-힣])\s+(?=조건부)", "", x)

    def take(rx):
        nonlocal x
        m = re.search(rx, x, re.I)
        if m:
            x = x[:m.start()] + " ¦ " + x[m.end():]
        return m

    inner, notes, price = [], [], []
    spread = take(_FMT_SPREAD)  # 변동금리 가산: KOFR+34bp, 3MCD+37
    code = take(r"\(?\s?(?:KR)?~\s?([A-Z]{1,3}\d{1,2}|\d[A-Z]\d{1,2}|\d{2}(?=[\s)]))(?![\d.])\s?\)?")
    code = code or take(r"\(\s?(?:KR)?" + _RATE0 + r"([A-Z]{1,3}\d{1,2})\s?\)")
    isin = take(r"KR[0-9A-Z]{10}(?![0-9A-Z])")
    while True:
        wd = take(r"(?<![가-힣])([%s])(?:욜|요일)?(?=\s*(?:[)/,¦\].]|\s|$))" % _WD)
        if not wd:
            break
        if wd[1] != _WD[day.weekday()] and not known_bond(t, day):
            return None, "요일이 날짜와 다름"
    while take(r"(?<![가-힣])(?:평일|휴\s?\d?|대체|만기)(?![가-힣])"):
        pass
    side = []
    qty = take(r"(?<![\d.*~+\-])(\d{1,4})\s?억(?!\s?\*)(?:\s?(팔자|사자))?")
    if qty and qty[2]:
        side.append(qty[2])
    if not qty:  # "팔자 100" = 100억(국고채와 같은 읽기)
        qty = take(r"(?<=[자%])\s+(\d{1,2}0)(?=\s*(?:\(|$))()")
    m = _FMT_NAME_RE.search(x)
    if not m or re.match(r"민|끝|팔자|사자|매도|매수|자투리|쿠폰|쿠|총|수반|언더|오버|오바|추가|동통|거래|변", m[1]):
        return None, "종목명 못 찾음"
    issuer, series = re.sub(r"\s", "", m[1]), m[2] or ""
    glued = re.match(r"(.*[가-힣])([A-Za-z]{1,2})$", issuer)
    if glued and re.fullmatch(r"\d{1,3}", series):  # "산금E88"이 "산금E" + "88"로 갈라진 것
        issuer, series = glued[1], glued[2] + series
    if re.match(r"[A-Za-z]", series):  # "산금E88", "중금 ag85" -> "산금(~E88)"
        if code:
            return None, "코드 두 개"
        code, series = [None, series], ""
    name = full_issuer(issuer) + series
    suffix = re.sub(r"\s", "", m[3] or "")
    x = x[:m.start()] + " ¦ " + x[m.end():]

    mp = take(r"(?<![가-힣])민\s?평?\s?[.:~]{0,2}\s?~?\s?(\d\.\d{1,3})(?!\d)\s?%?")
    tail = take(r"끝\s?전?\s?:?\s?(0?\.\d{1,3}|\d{1,2})(?!\d|\.\d)\s?원?")
    rating = take(r"(?<![A-Za-z0-9])(AAA|AA[+\-0]?|A[+\-0]|BBB[+\-0]?)(?![A-Za-z0-9])") or take(r"(?<=[\s,/(])(A)(?=\s*[)¦,/])")
    code = code or take(r"(?<![A-Za-z0-9+\-])" + _RATE0 + r"([A-Z]{1,2}\d{2})(?![A-Za-z0-9])")  # "(민3.895 끝전.90 G45)"
    if mp and not tail:
        tail = take(r"(?<![\d.+\-])(0?\.\d{1,2})(?![\d%])\s?원?")
    coupon = take(r"쿠폰?\s?:?\s?(\d\.\d{1,3})(?!\d)\s?%?")
    m = take(r"(?:(?<![가-힣])민\s?평?\s?)?(?<!\d)(?<!\d\.)([+\-])\s?(\d{1,2}(?:\.\d{1,2})?)\s?원")
    if m:
        price.append(m[1] + m[2] + "원")
    m = take(r"(?<![가-힣])(언더|언|오버|오바)\s?(\d{1,2}(?:\.\d{1,2})?)(?![\d.])")
    if m:
        price.append(("언더" if m[1].startswith("언") else "오버") + m[2])
    m = take(r"(?:(?<![가-힣])민\s?평?)?\s?([+\-])\s?(\d{1,2}(?:\.\d{1,2})?)\s?(?:bp|비피|빕)")
    if m:
        price.append(("언더" if m[1] == "-" else "오버") + m[2])
    if take(r"(?<![가-힣])민\s?평?(?=\s*(?:팔자|사자|매도|매수|¦|$|[~(]?\s?\d\.\d{2,4}))"):
        price.append("민평")
    for rx, label in _FMT_NOTES:
        hit = rx.search(x)
        if hit:
            x = rx.sub(" ¦ ", x)
            notes.append(label)
    if not price:  # 단위 없이 "-4 팔자", "민-3.5": 뜻을 짐작하지 않고 쓴 그대로
        m = take(r"(?<![가-힣\d.])(민\s?평?)?\s?([+\-])\s?(\d{1,2}(?:\.\d{1,2})?)(?=\s*(?:팔자|사자|매도|매수|[¦)]|$))")
        if m:
            price.append(("민" if m[1] else "") + m[2] + m[3])
    if len(price) > 1:
        return None, "호가 여러 개"
    if len(re.findall(r"(?<![\d.])\d\.\d{2,4}(?!\d)", x)) > 1:
        return None, "금리 여러 개"
    m = take(r"(?<![\d.+])(?:->|[=~→>])*\s?(?<![+\-])(\d\.\d{2,4}(?!\d)|\d\.\d(?=\s?%))\s?%?")
    # "한전(3.679 끝전 0.61) 팔자"는 민평인지 호가인지 모름. "+2원 3.82 팔자"처럼 호가 바로 뒤 금리만 인정
    at = re.search(r"[+\-]\s?\d+(?:\.\d+)?\s?원|언더|오버|오바|(?<![가-힣])민\s?평?\s?(?:팔자|사자)", t)
    if m and not mp and (tail or rating or not at or t.find(m[1]) < at.start()):
        return None, "민평 없는 금리"
    if m:
        price.append(m[1] + "%")

    side += re.findall(r"팔자|사자|매도|매수", x)
    x = re.sub(r"팔자|사자|매도|매수", " ¦ ", x)
    m = re.search(r"[¦\s]([+\-])\s*[¦\s)/]*$", x)  # "3.924-"
    if m:
        side.append("팔자" if m[1] == "-" else "사자")
        x = x[:m.start()]
    if fixed_side:
        side = []
    sides = {fixed_side} if fixed_side else {{"매도": "팔자", "매수": "사자"}.get(a, a) for a in side}
    if len(sides) != 1:
        return None, "방향 불명확"
    rest = re.sub(r"[¦\s()\[\]/,.%:;~|…\\*<>=→]", "", x)
    if rest:
        return None, "못 알아들은 글자: " + rest

    if tail:
        inner.append("끝." + tail[1].split(".")[-1])
    r = rating[1].upper() if rating else fill_rating(t) if rate else None
    if r:
        inner.append(r + "0" if r in ("AA", "A", "BBB") else r)
    if coupon:
        inner.append("쿠폰" + coupon[1])
    if spread:
        inner.append(re.sub(r"bps?|빕|수준|\s", "", spread[0], flags=re.I).upper() + "bp")
    parts = ["%d.%d.%d(%s)" % (day.year - 2000, day.month, day.day, _WD[day.weekday()]),
             name + suffix + ("(~%s)" % code[1].upper() if code else "") + ("(%s)" % isin[0] if isin else "")]
    if mp:
        parts.append("민 %s%%" % mp[1])
    if inner:
        parts.append("(%s)" % ", ".join(inner))
    parts += [sides.pop()] + price
    if qty:
        parts.append(qty[1] + "억")
    parts += notes
    return " ".join(parts), None


def _collapse(s):
    return re.sub(r"\s+", " ", s).strip()


def _quote_text(q1, q2):
    if not q2:
        return q1
    val = lambda s: int(s) / 10.0 if len(s) == 3 else float(int(s))  # noqa: E731
    diff = abs(val(q1) - val(q2))
    return None if diff == 0 or diff > 1.0 else "%s %s세트" % (q1, q2)


def _item(kind, text, key, bonds=(), corp=False, attrs=None):
    return {"kind": kind, "text": text, "key": key, "bonds": list(bonds), "corp": corp, "attrs": attrs}


def corp_key(text):
    """중복 판단용: 두 방에 같은 호가를 올리면서 띄어쓰기·괄호·끝 기호만 다른 것은 같은 것으로 봄"""
    return re.sub(r"[^0-9A-Za-z가-힣.+\-%]", "", text).strip(".")


_QUOTE_RE = re.compile(r"(\d\d\.\d+\.\d+)\([월화수목금토일]\) (\S+)(?: 민 ([\d.]+)%)?(?: \([^()]*\))? (팔자|사자|팔고|사고|/)(?: (.*))?$")
_PRICE_RE = re.compile(r"[+\-][\d.]+원|(?:언더|오버)[\d.]+|민평|민?[+\-][\d.]+|[\d.]+(?=%)")


def quote_identity(text):
    """정리된 회사채 문구 -> (종목+방향, 호가). 끝전·등급·수량·비고를 적고 안 적고는 같은 호가로 봄.
    "+1원"과 "+1원 3.905%"도 같음. 양식으로 못 바꾼 글은 글 전체가 같아야 같은 호가."""
    m = _QUOTE_RE.match(text)
    if not m:
        return (corp_key(text),), ""
    day, name, mp, side, rest = m[1], m[2], m[3], m[4], m[5] or ""
    bond = (day, name, side) + (() if re.search(r"\d", name) or not mp else (float(mp),))  # 회차가 없으면 민평으로 종목을 구분
    if side not in ("팔자", "사자") or "/" in rest:
        return bond, rest
    p = _PRICE_RE.match(rest)
    return bond, (p[0].rstrip("0").rstrip(".") if p and p[0][-1].isdigit() and "." in p[0] else p[0]) if p else ""


def classify(msg):
    orig = _collapse(msg)  # 원문 그대로 보내는 경우에 씀
    msg = _collapse(canonicalize_msb(orig))  # 종목 인식용(통안채 만기 표기 통일)
    if not msg:
        return []
    if CONFIRM_MARK in msg:  # 1) 거래
        m = TRADE_RE.search(msg)
        if not m:
            return []
        q = _quote_text(m.group("q1"), m.group("q2")) or m.group("q1")
        b = m.group("bond")
        return [_item("거래", "%s %s 거래" % (b, q), ("거래", b, q), [b])]

    legs = []  # 2)·3)
    for m in LEG_RE.finditer(msg):
        q = _quote_text(m.group("q1"), m.group("q2"))
        if q is None:
            continue
        d = m.group("dir")
        legs.append({"bond": m.group("bond"), "quote": q, "sign": _SIGN[d], "sw": d in _SWITCH_ONLY,
                     "qty": m.group("qty")})
    if len(legs) == 2 and legs[0]["sign"] != legs[1]["sign"]:
        a, b = legs
        text = "%s %s%s %s %s%s 교체" % (a["bond"], a["quote"], a["sign"], b["bond"], b["quote"], b["sign"])
        qty = b["qty"] or a["qty"]
        if qty:
            text += " %s억" % qty
        return [_item("교체", text, ("교체",) + tuple(a[k] for k in ("bond", "quote", "sign"))
                      + tuple(b[k] for k in ("bond", "quote", "sign")), [a["bond"], b["bond"]])]
    if legs and not any(l["sw"] for l in legs) and len({l["sign"] for l in legs}) == 1:
        out = []
        for l in legs:
            text = "%s %s%s" % (l["bond"], l["quote"], l["sign"]) + (" %s억" % l["qty"] if l["qty"] else "")
            out.append(_item("호가", text, ("호가", l["bond"], l["quote"], l["sign"]), [l["bond"]]))
        return out

    m = REL_RE.search(msg)  # 4)
    if m:
        text = "%s %s원 %s" % (m.group("bond"), m.group("adj"), m.group("dir"))
        return [_item("상대가격", text, ("상대가격", text), [m.group("bond")])]

    if ASK_RE.search(msg):  # 여기부터는 원문이 나가므로, 묻는 글은 안 보냄(위의 1~4는 가격이 있는 호가 부분만 나감)
        return []

    if "교체" in msg:  # 5) — 국고채/통안채 종목 2개 이상일 때만(회사채 교체는 7)로)
        bonds = [m.group("bond") for m in BOND_TOKEN_RE.finditer(msg)]
        if len(set(bonds)) >= 2:
            return [_item("스프레드교체", orig, ("스프레드교체", orig), bonds)]

    msb = MSB_LABEL_RE.findall(msg)  # 6) 통안채(만기 표기) — 호가 없이 사자/팔자 등만 있는 것은 원문 그대로
    if msb:
        if MSB_DIR_RE.search(msg):
            return [_item("통안", orig, ("통안", orig), list(dict.fromkeys(msb)))]
        return []  # "27.12.1통 호가 잇나여?" 같은 질문

    if (((MSG_DATE_RE.search(msg) or MD_DATE_RE.search(msg)) and CORP_DIR_RE.search(msg))  # 7)
            or (short_types(msg) and short_dated(msg) and SHORT_DIR_RE.search(msg))):
        return [_item("회사채", orig, ("회사채", corp_key(orig)), corp=True, attrs=corp_attrs(orig))]
    return []


def group_messages(lines):
    msgs, cur = [], None
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        m = HEADER_RE.match(s)
        if m:
            cur = {"sender": m.group("sender"), "parts": [m.group("msg")], "raw": s, "time": m.group("time")}
            msgs.append(cur)
        elif SYSTEM_LINE_RE.search(s) and len(s) < 40:
            cur = None
        elif cur is not None:
            cur["parts"].append(s)
            cur["raw"] += " / " + s
    for mm in msgs:
        mm["body"] = strip_signature(" ".join(mm["parts"]))
    return msgs


def is_old_message(hms, now=None):
    """글 머리의 시각 "13:39:23"이 지금보다 OLD_MSG_SEC 넘게 지났는지(자정 넘김 고려)"""
    h, m, s = map(int, hms.split(":"))
    now = now or datetime.datetime.now()
    age = (now.hour * 3600 + now.minute * 60 + now.second - h * 3600 - m * 60 - s) % 86400
    return OLD_MSG_SEC < age < 86400 - 3600


def complete_lines(text, st):
    """줄이 끝난 데까지만. 케이본드는 글마다 줄바꿈으로 끝내므로, 남는 조각은 쓰는 중인 글로 보고 다음에 읽음.
    두 번 연속 같은 조각이면(줄바꿈 없이 끝나는 창) 그대로 받아들임."""
    cut = text.rfind("\n") + 1
    tail, st["tail"] = st.get("tail"), text[cut:]
    return text if not text[cut:] or text[cut:] == tail else text[:cut]


def new_suffix(old, new, log, plen=None):
    """old = 지난번 이력의 끝부분, plen = 지난번 이력 전체 길이 -> 그 뒤에 새로 붙은 글.
    2026-12-16 사고: 끝 200자를 앞에서부터 찾았더니, 같은 긴 목록을 두 번 올린 글에서 첫 번째 것을 찾아 그 뒤 2시간치를
    새 글로 봄. 그래서 자리(plen)로 먼저 보고, 이력이 잘렸으면 긴 것부터 '마지막' 위치를 찾음(틀려도 덜 보내는 쪽)."""
    if not old:
        return ""
    if plen is not None and len(old) <= plen <= len(new) and new[plen - len(old):plen] == old:
        return new[plen:]
    for n in (len(old), 5000, 1000, 200):
        if n <= len(old):
            i = new.rfind(old[-n:])
            if i != -1:
                return new[i + n:]
    log("[경고] 이전 위치를 못 찾음(이력 창이 새로고침된 듯) — 이번 폴링은 건너뜀")
    return ""


# ════════════════════════════════════════════════════════════════════
#  회사채 조건 (말하듯이 입력 -> 발행사/만기/등급)
# ════════════════════════════════════════════════════════════════════
_RULE_RATING_RE = re.compile(
    r"(?<![A-Za-z0-9])(AAA|AA[+\-0]?|A[+\-0]?|BBB[+\-0]?|BB[+\-0]?)(?![A-Za-z0-9])\s*(이상|이하)?", re.I)
_YM_RE = re.compile(r"(?:20)?(?P<y>\d{2})\s*(?:년\s*(?P<m1>\d{1,2})\s*월|[.\-/]\s*(?P<m2>\d{1,2})(?![\d.]))")
_Y_RE = re.compile(r"(?:20)?(?P<y>\d{2})\s*년")

# ── 채권 구분(2026-12-16 사용자: 공사채를 전체 / RW 제로 / 발전자회사로, 특은채·은행채도 구분. "공사라는 말 안 들어가거나
# 줄임말도 다 포함") — 종목마스터의 발행사 이름과 실제 호가 950종의 표기로 만듦.
# RW 제로 = 사용자가 준 목록 9곳: 장학재단, 중벤공, 예금보험공사, 주택금융공사(MBS 포함), 토지주택공사, 해양진흥공사,
# 광해광업공단, 자산관리공사, 광물자원공사.
_B = r"(?<![가-힣A-Za-z])"  # 줄임말은 단어 첫머리에서만
_E = r"(?![A-Za-z])"
RW0_RE = re.compile(
    r"장학재단|" + _B + r"(?:한국)?장학"
    r"|중벤|중진공|중소벤처|벤처기업진흥|중소기업진흥|" + _B + r"중진"
    r"|예금보험|" + _B + r"예보"
    r"|주택금융|주금공|" + _B + r"(?:한국)?주금|(?<![A-Za-z])MBS" + _E + "|" + _B + r"HF" + _E +
    r"|토지주택|토주공|대한주택공사|한국토지공사|엘에이치|" + _B + r"(?:토주|토공|토지채|LH" + _E + r")"
    r"|해양진흥|해진공|" + _B + r"(?:해진|KOBC" + _E + r")"
    r"|광해|광업공단|" + _B + r"(?:한국)?광업공|KOMIR|코미르"
    r"|(?<!연합)자산관리공|" + _B + r"(?:한국)?자산관리(?!운용)|캠코|KAMCO|" + _B + r"(?:자관공|자산공)"  # 연합자산관리(유암코) 제외
    r"|광물자원|" + _B + r"(?:한국)?광물", re.I)
GENCO_RE = re.compile(
    r"수력원자력|한수원|KHNP|(?:남동|중부|서부|남부|동서)\s?발(?=전|채|\s|\d|$)"
    r"|" + _B + r"(?:KOEN|KOMIPO|KOWEPO|KOSPO|EWP)" + _E, re.I)
PUBLIC_RE = re.compile(
    r"공사(?!모)|공단(?!지)|한국전력|" + _B + r"(?:한전(?!산업|기술|KPS|KDN)|KEPCO)"
    r"|고속도로건설|국가철도|철도시설|철도공|" + _B + r"(?:한국철도|철공|코레일|국철)"
    r"|지역난방|" + _B + r"(?:한난|지난공)|한국가스(?!기술|텍)|" + _B + r"(?:가스공|가공|가스채|수공|수자원|석유공|석탄공|농어촌공)"
    r"|한국수자원|한국석유|한국공항|인국공|항만공|공항공|산업단지|산단공|주택도시보증|" + _B + r"(?:허그|HUG" + _E + r")"
    r"|해외인프라|경기주택|서울주택|도시개발공|" + _B + r"(?:GH|SH|IH|BMC)(?![A-Za-z])"
    r"|" + _B + r"(?:한)?도공|" + _B + r"(?:인|인천|부|부산|서|서울|경|경기|광|광주|대|대전|대구|울|울산|세종|평택|용인|하남|안산|김해|고양|과천)"
    r"(?:도공|도시공|교통공|주공|교공)|" + _B + r"(?:강원|충북|충남|전북|전남|경북|경남|제주|경|충|강|전|제)(?:개공|개발공)", re.I)
# 특은채: 산업·기업·수출입·농협·수협. 산은캐피탈, IBK캐피탈, 농협금융지주(농금지주) 같은 자회사·지주는 아님
_SUB = r"(?!\s?(?:캐|지주|금융지주|투자|증권|생명|손보|손해|저축|자산|연금|리스|카드))"
POLICY_RE = re.compile(
    r"산업금융|중소기업금융|" + _B + r"(?:산금|중금|농금|수금)" + _SUB + r"(?:\s*은행)?"
    r"|농업금융(?:채권)?|수산금융(?:채권)?|(?:한국)?산업은행|중소기업은행|(?:IBK)?기업은행|(?:한국)?수출입(?:은행|금융)?"
    r"|(?:농협|수협)(?:은행|중앙회)|" + _B + r"(?:산은|기은|수은|농은|KDB|IBK)(?=\s*(?:\d|채|$|\s))" + _SUB, re.I)
BANK_RE = re.compile(
    r"(?<!저축)(?<!상호)은행(?!\s*(?:보증|지주|연합))|스탠다드차타드|SC제일|씨티|(?:아이엠|iM|케이|카카오|토스)\s?뱅크"
    r"|" + _B + r"(?:국민|신한|우리|하나|KB국민|부산|대구|경남|광주|전북|제주)채" + r"|" + _B + r"(?:국은|신은|하은|부은|대은|경은|광은|전은|제은)(?![가-힣])"
    r"|" + _B + r"국민(?=\s*(?:\d|$|\s))", re.I)
COCO = "조건부자본증권"
# 일반채권이 아닌 단기물(2026-12-16 사용자: "전단채, 예담, CD, CP는 따로 분류"). 여기 걸리면 공사채·은행채·여전채 등에는 안 들어감.
# 예담(예금담보 유동화)은 CP나 전단채로 발행돼도 예담으로만 봄. "CD FRN", "3MCD+37"은 변동금리채라 CD가 아님.
SHORT = ["전단채", "CP", "CD", "예담"]
_SHORT_RES = {
    "예담": re.compile(r"예담(?:채|대)?|예금\s?담보|정기\s?예금", re.I),
    "전단채": re.compile(r"전단채|전단(?![지계])|전자단기사채|단기사채|(?<![A-Za-z])(?:AB)?STB(?![A-Za-z])|KRZS(?=[0-9A-Z]{8})", re.I),
    "CP": re.compile(r"(?<![A-Za-z])(?:AB)?CP(?![A-Za-z])|[시씨]피(?![드엔앤])|기업어음", re.I),
    "CD": re.compile(r"(?<![A-Za-z])CD(?![A-Za-z])(?!\s*(?:FRN|\+|91|금리|변동|연동))|[시씨]디(?!즈)|양도성\s?예금|KRZE(?=[0-9A-Z]{8})", re.I)}
_SHORT_DATE_RE = re.compile(r"(?<![\d./])(\d{2})([./])(\d{1,2})\2(\d{1,2})(?![\d/])")  # 27.1.22, 27/1/22
_SHORT_MD_RE = re.compile(r"^[^0-9A-Za-z가-힣]*(1[0-2]|0?[1-9])[./](3[01]|[12]\d|0?[1-9])(?![\d./%])|(?<![\d/.\-])(1[0-2]|0?[1-9])/(3[01]|[12]\d|0?[1-9])(?![\d/\-])")


def short_types(text):
    """-> {"CP"} 등. "하나은행 팔고 CP 사자"처럼 교체면 앞 종목으로 봄."""
    t = re.split(r"팔고|사고", text)[0]
    t = re.sub(_FMT_SPREAD, " ", t if t.strip() else text, flags=re.I)
    if _SHORT_RES["예담"].search(t):
        return {"예담"}
    out = {k for k in ("전단채", "CP") if _SHORT_RES[k].search(t)}
    # 민평이나 FRN이 적힌 글의 괄호 안 "CD"는 변동금리 기준을 적은 것
    if _SHORT_RES["CD"].search(strip_parens(t) if re.search(r"민\s?평?\s?[.:]?\s?\d|FRN", t, re.I) else t):
        out.add("CD")
    return out


def short_ym(text, today=None):
    """단기물 만기 -> (년, 월). "12/30", "12.24"처럼 연도가 없으면 오늘 이후 처음 오는 그 날짜."""
    m = _SHORT_DATE_RE.search(text)
    if m and 1 <= int(m[3]) <= 12:
        return 2000 + int(m[1]), int(m[3])
    m = _SHORT_MD_RE.search(text)
    if not m:
        return None
    mo, d = int(m[1] or m[3]), int(m[2] or m[4])
    today = today or datetime.date.today()
    return today.year + ((mo, d) < (today.month, today.day)), mo


def short_dated(text):
    """만기나 종목코드가 적힌 글인지. "3개월 시디 사자" 같은 막연한 수요 글은 채권과 똑같이 안 보냄."""
    return bool(short_ym(text) or re.search(r"KRZ[0-9A-Z]{9}", text))


SECTORS = ["공사채 전체", "RW 제로", "발전자회사", "특은채", "은행채", "여전채 전체", "카드채", "캐피탈채", COCO] + SHORT
# 여전채(2026-12-16): 카드사 + 캐피탈·할부·리스. 줄임말(국카, 현카, 메리츠캐…) 포함, 유동화는 뺌.
CARD_RE = re.compile(r"카드(?!로(?![가-힣])|론|대금)|(?<![가-힣])(?:케이비)?(?:국|삼|현|신|우|하|롯|비씨)카(?![가-힣])")
CAPITAL_RE = re.compile(r"캐피[탈털](?!로(?![가-힣]))|[가-힣A-Za-z]캐(?![가-힣])|커머셜|(?<![가-힣])현커(?![가-힣])"
                        r"|알씨아이|(?<![A-Za-z])RCI(?![A-Za-z])|(?:벤츠|폭스바겐|비엠더블유|BMW|토요타)\s?파이낸셜|오토리스|할부금융", re.I)
# 조건부자본증권(2026-12-16 사용자: 특은채·은행채에서 빼서 따로). "조건부"라고 안 쓰고 (상)/(신종)/(후)로만 적는 것은
# 은행·특은·금융지주 것만. 일반 회사·보험의 신종/후순위는 조건부가 아님. "중소기업은행(신)"은 일반 채권이라 "(신)"은 안 봄.
COCO_RE = re.compile(r"조건부|상각형|코코본드|(?<![A-Za-z])CoCo", re.I)
BANK_HOLDING_RE = re.compile(r"(?<!메리츠)(?<!메리츠금융)(?<!한투)(?<!한국투자)(?<!한국투자금융)(?:금융)?지주")  # 은행 없는 지주의 신종은 조건부 아님
COCO_BANK_RE = re.compile(r"\(상\s*[)/,]|신종|영구|후순위|\((?:[^()]*[/,\s])?후\s*[)/,]")


def corp_sectors(text):
    """회사채 호가 문구 -> 해당하는 구분들. 조건부자본증권이면 특은채·은행채에서는 뺌. 단기물이면 단기물 구분만."""
    st = short_types(text)
    if st:
        return st
    base, coco = _corp_base_sectors(text)
    return (base - {"특은채", "은행채"}) | {COCO} if coco else base


def strip_parens(text):
    for _ in range(3):
        text = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", " ", text)
    return text


def _corp_base_sectors(text):
    """-> (발행사 구분들, 조건부자본증권인지). 괄호 안("(AAA/은행보증)", "(우리은행)")은 발행사가 아니라서 안 봄."""
    t = strip_parens(text)
    out = set()
    if RW0_RE.search(t):
        out |= {"공사채 전체", "RW 제로"}
    if GENCO_RE.search(t):
        out |= {"공사채 전체", "발전자회사"}
    if PUBLIC_RE.search(t):
        out.add("공사채 전체")
    if POLICY_RE.search(t):
        out.add("특은채")
    if BANK_RE.search(POLICY_RE.sub(" ", t)):
        out.add("은행채")
    if "유동화" not in t:
        if CARD_RE.search(t):
            out |= {"여전채 전체", "카드채"}
        if CAPITAL_RE.search(t):
            out |= {"여전채 전체", "캐피탈채"}
    coco = bool(COCO_RE.search(text) or (COCO_BANK_RE.search(text) and (out & {"특은채", "은행채"} or BANK_HOLDING_RE.search(t))))
    return out, coco


_RULE_SECTOR_RES = [(k, _SHORT_RES[k]) for k in ("예담", "전단채", "CP", "CD")] + [
    ("RW 제로", re.compile(r"(?:(?<![A-Za-z])RW|위험\s*가중치?)\s*(?:제로|zero|0(?!\d)\s*%?)(?:\s*채권?)?|무위험(?:\s*채권?)?", re.I)),
    ("발전자회사", re.compile(r"발전\s*자회사(?:채권?)?|(?<![가-힣])(?:발전채|발전사|발전|발자)(?![가-힣])")),
    (COCO, re.compile(r"조건부(?:\s*자본증권|채권?)?|코코(?:본드|채)?(?![가-힣])|(?<![A-Za-z])CoCo", re.I)),
    ("특은채", re.compile(r"(?<![가-힣])특수?은행?채?(?![가-힣])")),
    ("은행채", re.compile(r"(?<![가-힣])은행채?(?![가-힣])")),
    ("여전채 전체", re.compile(r"(?<![가-힣])여전채?(?:\s*전체)?(?![가-힣])")),
    ("공사채 전체", re.compile(r"(?<![가-힣])공사채?(?:\s*전체)?(?![가-힣])")),
]
# 같은 회사의 다른 이름들(2026-12-16). 발행사 칸·제외 칸에 어느 이름으로 써도 같은 회사로 봄.
_NOT_BANK = r"(?!\s?(?:카|캐|금융|지주|투자|증권|생명|라이프|자산|저축|신탁|손|파이낸|에프|주택|연금|은행\s*보증))"
SAME_ISSUER = [re.compile(x, re.I) for x in [
    r"산업금융|산업은행|" + _B + r"(?:산금|산은|KDB)" + _SUB, r"중소기업은행|기업은행|" + _B + r"(?:중금|기은|IBK)" + _SUB,
    r"수출입|" + _B + r"수은", r"농업금융|농협(?:은행|중앙회|$)|" + _B + r"(?:농금|농은)" + _SUB, r"수산금융|수협|" + _B + r"수금" + _SUB,
    r"국민" + _NOT_BANK + "|" + _B + r"국은", r"신한" + _NOT_BANK + "|" + _B + r"신은", r"우리" + _NOT_BANK, r"하나" + _NOT_BANK + "|" + _B + r"하은",
    r"부산(?:은행|채)|" + _B + r"부은", r"대구(?:은행|채)|" + _B + r"대은|(?:아이엠|iM)\s?뱅크", r"경남(?:은행|채)|" + _B + r"경은",
    r"광주(?:은행|채)|" + _B + r"광은", r"전북(?:은행|채)|" + _B + r"전은", r"제주(?:은행|채)|" + _B + r"제은",
    r"스탠다드차타드|" + _B + r"SC(?:제일|은행|\s|$)", r"씨티",
    r"한국전력|" + _B + r"(?:한전(?!산업|기술|KPS|KDN)|KEPCO)", r"도로공사|고속도로건설|" + _B + r"(?:한)?도공",
    r"(?<!국가)철도공사|" + _B + r"(?:한국철도(?!시설)|철공|코레일)", r"국가철도|철도시설|" + _B + r"국철",
    r"지역난방|" + _B + r"(?:한난|지난공)", r"한국가스(?!기술|텍)|" + _B + r"(?:가스공|가공|가스채)", r"수자원|" + _B + r"수공",
    r"토지주택|토주공|대한주택공사|한국토지공사|엘에이치|" + _B + r"(?:토주|토공|토지채|LH" + _E + r")",
    r"중벤|중진공|중소벤처|벤처기업진흥|중소기업진흥|" + _B + r"중진", r"장학", r"예금보험|" + _B + r"예보",
    r"주택금융|주금공|" + _B + r"(?:한국)?주금|(?<![A-Za-z])MBS" + _E + "|" + _B + r"HF" + _E, r"해양진흥|해진공|" + _B + r"(?:해진|KOBC" + _E + r")",
    r"광해|광업공|KOMIR|코미르", r"(?<!연합)자산관리공|" + _B + r"(?:한국)?자산관리(?!운용)|캠코|KAMCO|" + _B + r"(?:자관공|자산공)",
    r"광물자원|" + _B + r"(?:한국)?광물", r"주택도시보증|" + _B + r"(?:허그|HUG" + _E + r")",
    r"경기주택|" + _B + r"(?:GH" + _E + r"|경기도공|경도공)", r"서울주택|" + _B + r"SH(?:공사)?" + _E, r"인천(?:광역시)?도시공|" + _B + r"(?:인도공|IH" + _E + r")",
    r"부산(?:광역시)?도시공|" + _B + r"(?:부도공|BMC" + _E + r")", r"인천국제공항|" + _B + r"인국공", r"서울교통|" + _B + r"(?:서교공|서울교공)",
    r"부산교통|" + _B + r"(?:부교공|부산교공)", r"수력원자력|한수원|KHNP", r"남동\s?발|KOEN", r"중부\s?발|KOMIPO", r"서부\s?발|KOWEPO",
    r"남부\s?발|KOSPO", r"동서\s?발|" + _B + r"EWP", r"알씨아이|" + _B + r"RCI", r"현대커머|" + _B + r"현커", r"연합자산관리|유암코|UAMCO"]]
_SECTOR_PARENT = {"RW 제로": "공사채 전체", "발전자회사": "공사채 전체", "카드채": "여전채 전체", "캐피탈채": "여전채 전체"}


def same_issuer(word, text):
    return any(rx.search(word) and rx.search(text) for rx in SAME_ISSUER)


def parse_exclude(s):
    """제외 칸 "신한은행, 발전자회사" -> (구분들, 이름들)"""
    s = re.sub(r"제외|빼고|말고", " ", s)
    sectors = set()
    for name, rx in _RULE_SECTOR_RES:
        if rx.search(s):
            sectors.add(name)
            s = rx.sub(" ", s)
    words = []
    for w in re.split(r"[\s,，·/()]+", s):
        if w in ("카드", "카드채", "카드사"):
            sectors.add("카드채")
        elif w in ("캐피탈", "캐피탈채", "캐피탈사", "캐"):
            sectors.add("캐피탈채")
        elif w and w not in _STOPWORDS:
            words.append(w)
    return sectors, words


def exclude_covers(sectors, s):
    """제외가 받으려는 구분을 통째로 지우는지(은행채 줄에서 '은행' 제외 등)"""
    ex = parse_exclude(s)[0]
    return bool(sectors) and all(x in ex or _SECTOR_PARENT.get(x) in ex or (x == "여전채 전체" and {"카드채", "캐피탈채"} <= ex)
                                 for x in sectors)


def is_excluded(s, text):
    """제외에 걸리는 호가인지. 잘못 나가는 것보다 덜 나가는 쪽이 안전하므로 괄호 안까지 넓게 봄."""
    sectors, words = parse_exclude(s)
    return bool(sectors & (corp_sectors(text) | (_corp_base_sectors(text)[0] if short_types(text) else set()))) or any(w.upper() in text.upper() or issuer_in_quote(w, text) or same_issuer(w, text)
                                                     for w in words)


_EXCLUDE_TOKEN = "(?:" + "|".join(rx.pattern for _, rx in _RULE_SECTOR_RES) + r"|[^\s,，·/]+)"
_EXCLUDE_RE = re.compile("(" + _EXCLUDE_TOKEN + r"(?:\s*[,，·/]\s*" + _EXCLUDE_TOKEN + r")*)\s*(?:은|는|을|를)?\s*(?:제외|빼고|말고)", re.I)
_STOPWORDS = {"만기", "회사채", "채권", "채", "이상", "이하", "등급", "물", "의", "및", "또는", "그리고", "월", "년"}


def _parse_ym(s, end=False):
    m = _YM_RE.search(s)
    if m:
        mo = int(m.group("m1") or m.group("m2"))
        if 1 <= mo <= 12:
            return (2000 + int(m.group("y")), mo), m.span()
    m = _Y_RE.search(s)
    if m:
        return (2000 + int(m.group("y")), 12 if end else 1), m.span()
    return None, None


def parse_rule(text):
    """'28년 3월 만기 카드채 AA- 이상' -> {"text","issuers","mat":[[y,m],[y,m]]|None,"ratings":[...]}. 못 읽으면 None."""
    t = text.strip()
    rest = re.sub(r"[()]", " ", t)
    # "은행채 신한은행 제외", "공사채 RW 제로, 발전자회사 빼고": '제외' 바로 앞 이름(쉼표로 이은 것 포함)만 뺌
    ex = []
    for m in _EXCLUDE_RE.finditer(rest):
        ex += [re.sub(r"(?<=...)[은는을를]$", "", w.strip()) for w in re.split(r"[,，·/]", m.group(1))]
    rest = _EXCLUDE_RE.sub(" ", rest)
    if re.search(r"제외|빼고|말고", rest):
        return None
    sectors = []
    for name, rx in _RULE_SECTOR_RES:
        if rx.search(rest):
            sectors.append(name)
            rest = rx.sub(" ", rest)
    if "공사채 전체" in sectors and ({"RW 제로", "발전자회사"} & set(sectors)):  # "공사채 RW 제로" = 공사채 중 RW 제로만
        sectors.remove("공사채 전체")
    sectors = [x for x in SECTORS if x in sectors]
    ratings = set()
    for m in _RULE_RATING_RE.finditer(rest):
        r = norm_rating(m.group(1))
        if r not in RATING_ORDER:
            continue
        i = RATING_ORDER.index(r)
        ratings |= set(RATING_ORDER[:i + 1] if m.group(2) == "이상" else
                       RATING_ORDER[i:] if m.group(2) == "이하" else [r])
    rest = _RULE_RATING_RE.sub(" ", rest)

    mat = None
    if "~" in rest:
        left, right = rest.split("~", 1)
        a, sa = _parse_ym(left)
        b, sb = _parse_ym(right, end=True)
        if a and b:
            mat = [list(a), list(b)]
            rest = left[:sa[0]] + " " + left[sa[1]:] + " " + right[:sb[0]] + " " + right[sb[1]:]
    if mat is None:
        m = _YM_RE.search(rest)
        if m and 1 <= int(m.group("m1") or m.group("m2")) <= 12:
            ym = [2000 + int(m.group("y")), int(m.group("m1") or m.group("m2"))]
            mat = [ym, ym]
            rest = rest[:m.start()] + " " + rest[m.end():]
        else:
            m = _Y_RE.search(rest)
            if m:
                y = 2000 + int(m.group("y"))
                mat = [[y, 1], [y, 12]]
                rest = rest[:m.start()] + " " + rest[m.end():]

    issuers = []
    for w in re.split(r"[\s,，·/]+", rest):
        w = w.strip()
        if not w or w in _STOPWORDS or w.isdigit():
            continue
        if len(w) > 1 and w.endswith("채"):
            w = w[:-1]
        if w and w not in _STOPWORDS and w not in issuers:
            issuers.append(w)
    if not (issuers or sectors or mat or ratings):
        return None
    # "산금 조건부", "은행채 조건부"(쉼표 없이) = 그중 조건부자본증권만. 쉼표로 나누면 둘 중 하나
    short = [x for x in sectors if x in SHORT]
    coco_only = not short and COCO in sectors and bool(issuers or len(sectors) > 1) and not re.search(r"[,，·/]", t)
    short_only = bool(short and (issuers or len(sectors) > len(short))) and not re.search(r"[,，·/]", t)  # "우리카드 CP", "은행 CD"
    if ex and exclude_covers(sectors, ", ".join(ex)):
        return None
    return {"text": t, "issuers": issuers, "sectors": sectors, "coco_only": coco_only, "short_only": short_only, "mat": mat, "exclude": ", ".join(ex),
            "ratings": [r for r in RATING_ORDER if r in ratings]}


def describe_rule(rule):
    parts = []
    if rule.get("coco_only"):
        parts.append("구분: " + "·".join([x for x in rule["sectors"] if x != COCO] + rule["issuers"]) + " 중 " + COCO + "만")
    elif rule.get("short_only"):
        parts.append("구분: " + "·".join([x for x in rule["sectors"] if x not in SHORT] + rule["issuers"]) + "의 "
                     + "·".join(x for x in rule["sectors"] if x in SHORT) + "만")
    elif rule.get("sectors"):
        parts.append("구분: " + "·".join(rule["sectors"]))
    if rule["issuers"] and not rule.get("coco_only") and not rule.get("short_only"):
        parts.append("발행사: " + "·".join(rule["issuers"]))
    if rule["mat"]:
        a, b = rule["mat"]
        parts.append("만기: %d.%02d" % tuple(a) + ("" if a == b else "~%d.%02d" % tuple(b)))
    rs = rule["ratings"]
    if rs:
        idx = [RATING_ORDER.index(r) for r in rs]
        contiguous = idx == list(range(idx[0], idx[0] + len(idx)))
        if contiguous and idx[0] == 0 and len(rs) > 1:
            parts.append("등급: %s 이상" % rs[-1])
        elif contiguous and idx[-1] == len(RATING_ORDER) - 1 and len(rs) > 1:
            parts.append("등급: %s 이하" % rs[0])
        else:
            parts.append("등급: " + ", ".join(rs))
    if rule.get("exclude"):
        parts.append("제외: " + rule["exclude"])
    return " · ".join(parts)


def is_plain_sector(rule, name):
    """만기·등급 없이 그 구분 하나뿐인 조건인지("공사채"와 "공사채 전체"는 같은 것) — 체크박스 표시용."""
    return rule.get("sectors") == [name] and not (rule["issuers"] or rule["mat"] or rule["ratings"] or rule.get("exclude"))


# ════════════════════════════════════════════════════════════════════
#  인포맥스 신용등급 (update_ratings.py가 만든 kbond_ratings.csv)
# ════════════════════════════════════════════════════════════════════
# 2026-12-16 사용자: "등급은 인포맥스에서 찾아봐". 호가에 등급이 안 적혀 있으면 만기일+발행사+회차로 종목을 찾아 그 등급을 씀.
RATINGS_PATH = os.path.join(HERE, "kbond_ratings.csv")
_NAME_ABBR = [("KB", "케이비"), ("IBK", "아이비케이"), ("SK", "에스케이"), ("LS", "엘에스"), ("LG", "엘지"), ("GS", "지에스"),
              ("NH", "엔에이치"), ("BC", "비씨"), ("JB", "제이비"), ("BNK", "비엔케이"), ("DB", "디비"), ("IM", "아이엠"), ("HD", "에이치디"),
              ("CJ", "씨제이"), ("KT", "케이티"), ("S-OIL", "에쓰오일"), ("SOIL", "에쓰오일"), ("에쓰-오일", "에쓰오일"), ("에스오일", "에쓰오일"), ("광역시도시공사", "도시공사"), ("석유화학", "석화"), ("엔솔", "에너지솔루션"),
              ("금융지주", "지주"), ("캐피탈", "캐"), ("카드", "카"), ("커머셜", "커")]
_NAME_SHORT = {"우금캐": "우리금융캐", "제이비우캐": "제이비우리캐", "한투캐": "한국투자캐", "농캐": "농협캐", "메캐": "메리츠캐", "롯캐": "롯데캐",
               "국카": "국민카", "삼카": "삼성카", "현카": "현대카", "신카": "신한카", "우카": "우리카", "하카": "하나카", "롯카": "롯데카",
               "현커": "현대커", "한투지주": "한국투자지주", "농금지주": "농협지주", "롯쇼": "롯데쇼핑", "유암코": "연합자산관리",
               "한투증권": "한국투자증권", "미래에셋": "미래에셋증권", "산금": "산업금융", "산업은행": "산업금융", "중금": "중소기업은행", "기업은행": "중소기업은행",
               "농금": "농업금융", "농금은행": "농업금융", "농금중앙회": "농업금융", "수금": "수산금융", "수출입": "한국수출입금융",
               "수출입은행": "한국수출입금융", "신한": "신한은행", "하나": "하나은행", "우리": "우리은행", "국민": "국민은행",
               "아이비캐": "아이비케이캐", "케이비카": "케이비국민카", "케이비국카": "케이비국민카", "가공": "한국가스공사",
               "공급망": "공급망안정화기금",
               "한전": "한국전력", "인도공": "인천도시공사", "한수원": "한국수력원자력", "캠코": "한국자산관리공사"}
_SPECIAL_RE = re.compile(r"보증(?!공사)|신종|조건부|영구|후순위|\((?:[^()]*[/,\s])?후\s*[)/,]|\(상\s*[)/,]|콜|call", re.I)
_HYBRID_RE = re.compile(_SPECIAL_RE.pattern.replace("보증(?!공사)|", "").replace("|콜|call", ""), re.I)


def norm_issuer(s):
    s = re.sub(r"\s+", "", s).upper()
    for a, b in _NAME_ABBR:
        s = s.replace(a, b)
    s = re.sub(r"FRN$", "", s)
    s = re.sub(r"^(산금|중금|농금|수금)채?[A-Z]{1,2}$", r"\1", s)  # "산금E88", "중금AG85"
    s = re.sub(r"(?<=..)채권?$", "", s)
    return _NAME_SHORT.get(s, s)


def split_bond_name(name):
    """'신한카드2174-3(사)' -> ('신한카', '2174-3')"""
    name = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", " ", name)
    m = re.search(r"([A-Za-z][A-Za-z&\-]{1,8}(?=\s?\d)|[A-Za-z&\-]*[가-힣][가-힣A-Za-z&\-]*(?:\s(?:캐피탈|카드)(?![가-힣]))?)\s*제?\s*(\d{1,4}(?:-\d{1,4})*)?", name)
    return (norm_issuer(re.sub(r"제$", "", m.group(1))), m.group(2) or "") if m else ("", "")


def quote_issuer(text):
    """회사채 호가 문구 -> (발행사, 회차). 만기일·요일은 빼고 찾음."""
    rest = re.sub(r"(?<![\d.])\d{2}([. /])\d{1,2}\1\d{1,2}\.?(?!\d)", " ", text)
    rest = re.sub(r"(?<![가-힣])(?:만기|[월화수목금토일](?=\s))", " ", rest)
    return split_bond_name(rest)


class Ratings:
    def __init__(self, path=RATINGS_PATH):
        self.path, self.mtime = path, None
        self.clear()

    def clear(self):
        self.by_isin, self.by_mat, self.by_issuer, self.asof, self._cache = {}, {}, {}, "", {}

    def add(self, isin, name, mat, rating, guar, sub):
        r = norm_rating(rating)
        if r not in RATING_ORDER:
            return
        issuer, series = split_bond_name(name)
        self.by_isin[isin] = r
        special = bool(guar == "보증" or guar == "일반보증" or sub not in ("", "선순위") or _SPECIAL_RE.search(name))
        self.by_mat.setdefault(mat, []).append((issuer, series, r, special))
        if not special:
            self.by_issuer.setdefault(issuer, set()).add(r)

    def refresh(self):
        """파일이 새로 생겼거나 바뀌었으면 다시 읽음 -> 읽었으면 True"""
        try:
            m = os.path.getmtime(self.path)
        except OSError:
            return False
        if m == self.mtime:
            return False
        self.mtime = m
        self.clear()
        with open(self.path, encoding="utf-8-sig", newline="") as f:
            rows = csv.reader(f)
            self.asof = next(rows, [""])[-1].replace("조회일", "").strip()
            for r in rows:
                if len(r) >= 6:
                    self.add(*r[:6])
        return True

    def lookup(self, text):
        """회사채 호가 문구 -> 등급 또는 None(확실하지 않으면 None)"""
        if text not in self._cache:
            if len(self._cache) > 5000:
                self._cache.clear()
            self._cache[text] = self._lookup(text)
        return self._cache[text]

    def _lookup(self, text):
        if not self.by_isin or short_types(text):  # CP·CD·전단채는 채권 등급과 다름
            return None
        m = re.search(r"KR[0-9A-Z]{10}(?![0-9A-Z])", text)
        if m and m.group(0) in self.by_isin:
            return self.by_isin[m.group(0)]
        d = re.search(r"(?<![\d.])(\d{2})([. /])(\d{1,2})\2(\d{1,2})(?!\d)", text)
        issuer, series = quote_issuer(text)
        if len(issuer) < 2:
            return None
        if d:
            mat = "20%s-%02d-%02d" % (d.group(1), int(d.group(3)), int(d.group(4)))
            day = self.by_mat.get(mat, [])
            same = [b for b in day if b[0] == issuer]
            if not same and len(issuer) >= 3:  # "국민카드" = "케이비국민카드", "알씨아이파이낸셜" = "알씨아이파이낸셜서비스.."
                same = [b for b in day if b[0].endswith(issuer) or (issuer.endswith(b[0]) and len(b[0]) >= 3)
                        or (b[0].startswith(issuer) and len(issuer) >= 4)]
            exact = [b for b in same if series and b[1] == series]
            if _HYBRID_RE.search(text) and not exact:  # "산금 조건부"를 같은 날 만기인 일반 산금채로 보지 않게
                same = [b for b in same if b[3]]
            found = {b[2] for b in (exact or same)}
            if found:
                return found.pop() if len(found) == 1 else None
        if _SPECIAL_RE.search(text):  # 보증채·후순위 등은 발행사 등급과 다름
            return None
        found = self.by_issuer.get(issuer) or self.by_issuer.get("한국" + issuer) or set()  # 목록에 아직 없는 새 종목: 그 발행사 일반 채권이 모두 같은 등급일 때만
        return next(iter(found)) if len(found) == 1 else None


RATINGS = Ratings()


def rule_matches(rule, item, include_unrated):
    text, attrs = item["text"], item["attrs"] or {}
    sectors = rule.get("sectors") or []
    if rule.get("exclude") and is_excluded(rule["exclude"], text):
        return False
    st = short_types(text)
    if st or rule.get("short_only"):  # 단기물은 그 구분을 고른 조건에만. "한화", "28년 AA- 이상" 같은 채권 조건에는 안 걸림
        if not st & set(sectors):
            return False
        if rule.get("short_only") and not (any(w in text for w in rule["issuers"]) or _corp_base_sectors(text)[0] & set(sectors)):
            return False
    elif rule.get("coco_only"):
        base, coco = _corp_base_sectors(text)
        if not coco or not (any(w in text for w in rule["issuers"]) or base & set(sectors)):
            return False
    elif (rule["issuers"] or sectors) and not (any(w in text for w in rule["issuers"])
                                               or corp_sectors(text) & set(sectors)):
        return False
    if rule["mat"]:
        ym = attrs.get("ym")
        if not ym or not (tuple(rule["mat"][0]) <= tuple(ym) <= tuple(rule["mat"][1])):
            return False
    if rule["ratings"]:
        r = attrs.get("rating") or RATINGS.lookup(text)  # 호가에 적힌 등급이 먼저, 없으면 인포맥스
        if r is None:
            return include_unrated
        if r not in rule["ratings"]:
            return False
    return True


# ════════════════════════════════════════════════════════════════════
#  설정
# ════════════════════════════════════════════════════════════════════
# 구분표(2026-12-16 사용자: "공사채, 특은채, 은행채, 여전채 조건도 추가"). 받는 사람마다
#   corp_rows = {"은행채": {"on": True, "from": "28.1", "to": "28.6", "rating": "AA-", "issuers": "", "exclude": "신한은행"}, ...}
# 칸에 친 글자를 그대로 저장. 한 줄 안은 모두 만족, 여러 줄은 하나라도 맞으면 보냄. 만기를 못 읽는 줄은 아무것도 안 보냄.
CORP_TABLE = [("공사채", [("공사채 전체", "전체"), ("RW 제로", "RW 제로"), ("발전자회사", "발전자회사")]),
              ("특은채", [("특은채", "전체")]),
              ("은행채", [("은행채", "전체")]),
              ("여전채", [("여전채 전체", "전체"), ("카드채", "카드"), ("캐피탈채", "캐피탈")]),
              ("조건부자본증권", [(COCO, "전체")]),
              ("단기물", [(x, x) for x in SHORT])]
NO_RATING_ROWS = {"RW 제로"} | set(SHORT)  # 장학재단 등은 인포맥스에도 등급이 없어 등급을 걸면 빠짐


def parse_ym_cell(s, end=False):
    """만기 칸 "28.3" / "28년 3월" / "2803" / "28" / "2028" -> (2028, 3). 빈 칸 -> None. 못 읽으면 ValueError."""
    s = re.sub(r"\s+", "", s)
    if not s:
        return None
    m = (re.fullmatch(r"(?:20)?(\d{2})년?", s) or re.fullmatch(r"(?:20)?(\d{2})[.\-/년](\d{1,2})월?", s)
         or re.fullmatch(r"(?!20)(\d{2})(\d{2})", s))
    if not m:
        raise ValueError(s)
    mo = int(m.group(2)) if m.lastindex > 1 else (12 if end else 1)
    if not 1 <= mo <= 12:
        raise ValueError(s)
    return 2000 + int(m.group(1)), mo


def row_rule(name, row):
    """구분표 한 줄 -> 조건. 만기를 못 읽거나 앞뒤가 바뀌었거나, 제외가 그 구분 전체면 ValueError."""
    a, b = parse_ym_cell(row.get("from", "")), parse_ym_cell(row.get("to", ""), end=True)
    if a and b and a > b:
        raise ValueError("만기 순서")
    if exclude_covers([name], row.get("exclude", "")):
        raise ValueError("전부 제외")
    rating = row.get("rating", "") if name not in NO_RATING_ROWS else ""
    return {"text": name, "issuers": [], "sectors": [name], "coco_only": False, "exclude": row.get("exclude", "").strip(),
            "mat": [list(a or (2000, 1)), list(b or (2099, 12))] if a or b else None,
            "ratings": RATING_ORDER[:RATING_ORDER.index(rating) + 1] if rating in RATING_ORDER else []}


def row_issuers(row):
    return [w for w in re.split(r"[\s,，·/]+", row.get("issuers", "")) if w]


def issuer_in_quote(word, text):
    """발행사 칸의 이름이 호가의 발행사인지. 줄임말도 같은 회사로 봄(국민카드 = 국카 = KB국카)."""
    if word in strip_parens(text) or same_issuer(word, strip_parens(text)):
        return True
    issuer, short = quote_issuer(text)[0], re.sub(r"\s+", "", word).upper()
    for a, b in _NAME_ABBR:
        short = short.replace(a, b)
    return len(short) >= 2 and (short in issuer or _NAME_SHORT.get(short, short) in issuer)


def row_matches(name, row, item, include_unrated):
    if not row.get("on"):
        return False
    try:
        rule = row_rule(name, row)
    except ValueError:
        return False
    words = row_issuers(row)
    return rule_matches(rule, item, include_unrated) and (not words or any(issuer_in_quote(w, item["text"]) or (name in SHORT and w in item["text"]) for w in words))


def rows_on(r):
    return [n for n, row in r.get("corp_rows", {}).items() if row.get("on")]


class Settings:
    def __init__(self, path=SETTINGS_PATH):
        self.path = path
        self.data = {"sources": [dict(s) for s in DEFAULT_SOURCES], "dedup_sec": DEDUP_SEC, "recipients": []}

    def load(self, log):
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.data.update(json.load(f))
        elif os.path.exists(LEGACY_LIST_PATH):
            self._migrate_legacy(log)
        if "source_room" in self.data:  # v0.3 설정 -> 감시 방 여러 개로
            self.data.pop("source_room")
            self.data["sources"] = [dict(s) for s in DEFAULT_SOURCES]
        if self.data.get("sources_ver", 1) < 2:  # 블커본드에서 회사채도 읽기로 함(한 번만 바꿈 — 그 뒤 직접 고친 것은 그대로 둠)
            for src in self.data["sources"]:
                if src["room"] == DEFAULT_SOURCES[0]["room"] and src["take"] == "국고":
                    src["take"] = "전체"
                    log("'%s' 방에서 회사채 호가도 읽기로 바꿈" % src["room"])
            self.data["sources_ver"] = 2
        if self.data["sources_ver"] < 3:  # 레드본드 방도 읽기(2026-12-16 사용자, 한 번만)
            if DEFAULT_SOURCES[2]["room"] not in self.source_rooms:
                self.data["sources"].append(dict(DEFAULT_SOURCES[2]))
                log("'%s' 방에서도 회사채 호가를 읽기로 함" % DEFAULT_SOURCES[2]["room"])
            self.data["sources_ver"] = 3
        for r in self.data["recipients"]:
            r.setdefault("enabled", True)
            r.setdefault("bonds", [])
            r.setdefault("corp_all", False)
            r.setdefault("corp_unrated", False)
            rules = r.setdefault("corp_rules", [])
            for kw in r.pop("corp_keywords", []):  # v0.3 회사채 단어 -> 조건
                pr = parse_rule(kw)
                if pr:
                    rules.append(pr)
            rows = r.setdefault("corp_rows", {})
            for i, rule in enumerate(rules):  # 예전 버전이 저장한 조건은 입력한 글자를 지금 기준으로 다시 해석
                rules[i] = parse_rule(rule["text"]) or rule
                if describe_rule(rules[i]) != describe_rule(rule):
                    log("'%s' 회사채 조건 '%s'을(를) 새 기준으로 바꿈: %s" % (r["name"], rule["text"], describe_rule(rules[i])))
            for rule in list(rules):  # 예전 구분 체크박스 -> 구분표의 같은 줄
                name = next((n for n in SECTORS if is_plain_sector(rule, n)), None)
                if name and not rows.get(name):
                    rows[name] = {"on": True}
                    rules.remove(rule)
                    log("'%s' 회사채 구분 '%s'을(를) 구분표로 옮김" % (r["name"], name))
        if not self.data.get("short_ver"):  # 단기물을 따로 뺌(한 번만): "전부 보냄"이던 사람은 받던 그대로 받게 네 줄을 켜둠
            for r in self.data["recipients"]:
                if r["corp_all"]:
                    for k in SHORT:
                        r["corp_rows"].setdefault(k, {"on": True})
                    log("'%s' 전단채·CP·CD·예담을 구분표의 '단기물' 줄로 옮김(받던 대로 켜둠)" % r["name"])
            self.data["short_ver"] = 1
        self.save()

    def _migrate_legacy(self, log):
        bonds, rules, corp_all = [], [], False
        with open(LEGACY_LIST_PATH, encoding="utf-8-sig") as f:
            for line in f:
                line = line.split("#", 1)[0].strip()
                if not line:
                    continue
                if line == "회사채전체":
                    corp_all = True
                elif re.fullmatch(BOND_PAT, line):
                    bonds.append(line)
                elif parse_rule(line):
                    rules.append(parse_rule(line))
        self.data["recipients"].append({"name": DEFAULT_TEST_ROOM, "enabled": True, "bonds": bonds,
                                        "corp_all": corp_all, "corp_unrated": False, "corp_rows": {}, "corp_rules": rules})
        log("이전 forward_bonds.txt 목록(%d종목)을 '%s' 받는 사람으로 옮김" % (len(bonds), DEFAULT_TEST_ROOM))

    def save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)

    @property
    def sources(self):
        return self.data["sources"]

    @property
    def source_rooms(self):
        return {s["room"] for s in self.sources}

    @property
    def recipients(self):
        return self.data["recipients"]

    def get(self, name):
        return next((r for r in self.recipients if r["name"] == name), None)


def source_takes(take, item):
    return take == "전체" or (take == "회사채") == item["corp"]


def recipient_wants(r, item):
    if not r["enabled"]:
        return False
    if item["corp"]:
        return corp_match(r, item) is not None
    return any(b in r["bonds"] for b in item["bonds"])


def corp_match(r, item):
    """받지 않으면 None, 만기를 지정한 조건에만 걸리면 "만기", 그 밖에는 "일반" """
    if r["corp_all"] and not short_types(item["text"]):
        return "일반"
    dated = [bool(row.get("from", "").strip() or row.get("to", "").strip())
             for n, row in r.get("corp_rows", {}).items() if row_matches(n, row, item, r["corp_unrated"])]
    dated += [bool(rule.get("mat")) for rule in r["corp_rules"] if rule_matches(rule, item, r["corp_unrated"])]
    return None if not dated else "만기" if all(dated) else "일반"


def recipient_has_any(r):
    return r["enabled"] and (r["bonds"] or r["corp_all"] or r["corp_rules"] or rows_on(r))


# ════════════════════════════════════════════════════════════════════
#  전달 엔진
# ════════════════════════════════════════════════════════════════════
_TYPE_KEYS_SPECIAL = re.compile(r"([+^%~(){}\[\]])")


def ts():
    return datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]


def write_log_file(line):
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def wait_for_text(hwnd, text, timeout=1.5):
    """type_keys는 키 입력을 대기열에 넣고 바로 돌아옴 — 케이본드가 아직 다 처리 못 했을 수 있음.
    2026-12-14 실사용: 바로 읽으면 '2', '통'처럼 앞부분만 보여서 정상 전송을 취소했음 → 다 들어올 때까지 기다림.
    의도한 문구의 앞부분이 아닌 게 보이면(엉뚱한 입력) 즉시 실패."""
    deadline = time.time() + timeout
    while True:
        typed = _collapse(get_text(hwnd))
        if typed == text:
            return True, typed
        if not text.startswith(typed) or time.time() > deadline:
            return False, typed
        time.sleep(0.02)


def wait_until_empty(hwnd, timeout=1.0):
    deadline = time.time() + timeout
    while get_text_length(hwnd) > 0:
        if time.time() > deadline:
            return False
        time.sleep(0.02)
    return True


class Engine:
    def __init__(self, settings, log, can_send=True):
        self.s = settings
        self.log = log
        self.can_send = can_send
        self.enabled = False
        self.recent = {}
        self.stats = {"detected": 0, "sent": 0, "held": 0, "noone": 0}
        self.src = {}  # room -> {"hwnd","prev","plen","last_try","last_err"}
        self._compose_cache = {}
        self._sent_times = {}  # 받는 사람 -> 최근 1분 전송 시각들
        self.paused = set()  # 1분 한도를 넘어 멈춘 받는 사람(저장 안 함 — 다시 켜거나 새로 열면 풀림)
        self._bg_mode = {}
        self.guard = FocusGuard()
        self.outbox = {}  # 1:N 창 -> 차례를 기다리는 [(들어온 시각, 문구)]
        self._multi_last = {}
        self._rep_sent = {}  # (받는 사람, 전송 ON 여부, 종목+방향) -> {호가: 보낸 시각}
        self._rep_text = {}  # (받는 사람, 문구) -> 위 기록의 자리. 보류되면 안 보낸 것으로 되돌림
        self._seen = {}  # (올린 사람, 종목+방향) -> {호가: 마지막으로 올린 시각}

    def set_enabled(self, on):
        if on:
            reason = None
            if not self.can_send:
                reason = "이 실행 모드에서는 전송할 수 없음"
            elif not is_admin():
                reason = "관리자 권한이 아님(케이본드가 관리자 권한이라 입력이 막힘) — 파일을 다시 더블클릭해서 '예'를 눌러주세요"
            elif not any(recipient_has_any(r) for r in self.s.recipients):
                reason = "받기가 켜져 있고 종목/회사채 조건이 있는 받는 사람이 없음"
            if reason:
                self.log("[ON 거부] " + reason)
                return False
        if on:
            for name in list(self.paused):
                self.resume(name)
        self.enabled = on
        self.outbox.clear()
        self.log("전송 ON — 지금부터 실제로 보냅니다" if on else "전송 OFF — 감지·로그만 합니다(전송 안 함)")
        return True

    def _guarding(self):
        return self.can_send and self.s.data.get("restore_focus", True)

    def poll(self):
        for msg in self.guard.drain():  # 감시 스레드의 기록은 여기서(화면 스레드) 로그로 남김
            self.log(msg)
        self.flush_outbox()
        wg = _win32gui()
        for src in self.s.sources:
            room = src["room"]
            st = self.src.setdefault(room, {"hwnd": None, "prev": "", "plen": 0, "last_try": 0.0, "last_err": None})
            if st["hwnd"] is None or not wg.IsWindow(st["hwnd"]):
                if time.time() - st["last_try"] < REATTACH_EVERY_SEC:
                    continue
                st["last_try"] = time.time()
                try:
                    h = find_chat_window(room)
                    if not h:
                        raise RuntimeError("'%s' 창이 열려 있지 않음" % room)
                    st["hwnd"] = find_history_control(h)
                    st["prev"] = complete_lines(get_text(st["hwnd"]), st)
                    st["plen"] = len(st["prev"])
                    st["last_err"] = None
                    self.log("감시 시작: %s (%s, 기존 이력 %d자는 무시)" % (room, src["take"], st["plen"]))
                except Exception as e:
                    if str(e) != st["last_err"]:
                        self.log("[대기] %s — 창을 열어두면 자동으로 연결합니다" % e)
                        st["last_err"] = str(e)
                    st["hwnd"] = None
                continue
            n = get_text_length(st["hwnd"])
            if n == st["plen"]:
                continue
            cur = complete_lines(get_text(st["hwnd"]), st)
            suffix = new_suffix(st["prev"], cur, self.log, st["plen"])
            st["prev"], st["plen"] = cur[-MAX_KEEP_CHARS:], len(cur)
            if suffix:
                self.handle_lines(suffix.split("\r\n"), src["take"], live=True)

    def handle_lines(self, lines, take, replay=False, live=False):
        dedup = self.s.data.get("dedup_sec", DEDUP_SEC)
        msgs = group_messages(lines)
        if live:
            fresh = [m for m in msgs if not is_old_message(m["time"])]
            if len(fresh) < len(msgs):
                self.log("[경고] 올라온 지 %d분 넘은 글 %d개가 새 글처럼 들어와서 보내지 않음" % (OLD_MSG_SEC // 60, len(msgs) - len(fresh)))
            msgs = fresh
        for mm in msgs:
            for item in self.items_of(mm["body"]):
                if not source_takes(take, item):
                    continue
                self.stats["detected"] += 1
                targets = [r["name"] for r in self.s.recipients if recipient_wants(r, item)]
                if not targets:
                    self.stats["noone"] += 1
                    if replay:
                        self.log("[받을 사람 없음·%s] %s" % (item["kind"], item["text"]))
                    continue
                text, key = item["text"], tuple(item["key"])  # 조건은 원문으로 보고, 보내는 문구만 양식에 맞춤
                if item["corp"] and self.s.data.get("corp_format", True):
                    text = tidy_corp(text)
                    key = ("회사채", corp_key(text))
                wait = self.s.data.get("dedup_corp_sec", DEDUP_CORP_SEC) if item["corp"] else dedup
                ident = quote_identity(text if self.s.data.get("corp_format", True) else tidy_corp(text)) if item["corp"] else None
                if ident:
                    self._seen.setdefault((mm["sender"], ident[0]), {})[ident[1]] = time.time()
                for name in targets:
                    r = self.s.get(name)
                    mins = r.get("corp_repeat_min", REPEAT_MIN) if ident and corp_match(r, item) == "만기" else 0
                    if replay:
                        pass
                    elif mins:
                        if not self._repeat_ok(name, mm["sender"], ident, mins, text):
                            continue
                    else:
                        k = (name,) + key
                        last = self.recent.get(k)
                        if last is not None and time.time() - last < wait:
                            continue
                        self.recent[k] = time.time()
                    if self.enabled and not replay:
                        self.submit(name, text)
                    else:
                        self.log("[OFF·%s] → %s : %s" % (item["kind"], name, text))

    def _repeat_ok(self, name, sender, ident, mins, text):
        """만기 지정 조건: 같은 종목·방향·호가는 mins분에 한 번. 올린 사람이 그 사이 다른 호가를 냈다가 돌아온 것은
        호가가 바뀐 것이라 보냄(여러 딜러가 서로 다른 호가를 번갈아 올리는 것은 바뀐 게 아님)."""
        (bond, price), now = ident, time.time()
        k = (name, self.enabled, bond)  # 전송 OFF일 때 화면에만 나온 것은 보낸 것으로 치지 않음
        last = self._rep_sent.setdefault(k, {}).get(price)
        moved = max([t for p, t in self._seen.get((sender, bond), {}).items() if p != price], default=None)
        if last is not None and now - last < mins * 60 and not (moved is not None and moved > last):
            return False
        self._rep_sent[k][price] = now
        self._rep_text[(name, text)] = (k, price)
        return True

    def items_of(self, body):
        for item in classify(body):
            parts = split_corp(item["text"]) if item["corp"] and self.s.data.get("corp_format", True) else [item["text"]]
            if len(parts) == 1:
                yield item
            else:  # 한 글에 여러 종목: 종목마다 조건을 따로 봄
                for x in parts:
                    yield _item(item["kind"], x, ("회사채", corp_key(x)), corp=True, attrs=corp_attrs(x))

    def hold(self, name, text, reason):
        k, price = self._rep_text.pop((name, text), (None, None))
        if k:  # 안 나갔으니 다음에 같은 호가가 올라오면 보냄
            self._rep_sent[k].pop(price, None)
        self.stats["held"] += 1
        self.log("[보류] → %s : %s — %s" % (name, text, reason))

    def _compose_for(self, name):
        wg = _win32gui()
        c = self._compose_cache.get(name)
        if c and wg.IsWindow(c):
            return c
        h = find_chat_window(name)
        if not h:
            return None
        c = find_compose_control(h)
        self._compose_cache[name] = c
        return c

    def resume(self, name):
        self.paused.discard(name)
        self._sent_times.pop(name, None)  # 안 비우면 풀자마자 또 걸림
        self.log("'%s' 다시 보냄(한도 초과로 멈췄던 것 해제)" % name)

    def _rate_ok(self, name):
        now = time.time()
        times = self._sent_times[name] = [t for t in self._sent_times.get(name, []) if now - t < 60]
        cap = self.s.data.get("max_sends_per_min", MAX_SENDS_PER_MIN)
        if len(times) >= cap:
            self.paused.add(name)
            self.log("[멈춤] '%s'에게 1분 동안 %d건을 넘게 보내려 해서 이 사람만 멈췄습니다 — 다른 사람에게는 계속 보냅니다. "
                     "다시 보내려면 왼쪽에서 고르고 [받기 켜기/끄기]" % (name, cap))
            return False
        return True

    def submit(self, name, text):
        """1:N은 간격을 두고 차례로, 나머지는 바로"""
        if find_chat_window_kind(name)[1] != "1:N":
            self.send(name, text)
            return
        self.outbox.setdefault(name, []).append((time.time(), text))
        self.flush_outbox()

    def flush_outbox(self):
        for name, q in list(self.outbox.items()):
            r = self.s.get(name)
            if not self.enabled or not r or not r["enabled"]:
                q.clear()
            while q:
                t, text = q[0]
                if time.time() - t > MULTI_WAIT_MAX_SEC:
                    q.pop(0)
                    self.hold(name, text, "1:N 차례를 기다리다 %d초가 지나 건너뜀" % MULTI_WAIT_MAX_SEC)
                    continue
                if name not in self.paused and time.time() - self._multi_last.get(name, 0) < MULTI_GAP_SEC:
                    break
                q.pop(0)
                self.send(name, text)
                self._multi_last[name] = time.time()

    def send(self, name, text):
        if name in self.s.source_rooms:  # 감시하는 방에는 절대 안 보냄
            self.hold(name, text, "감시 대상 방에는 보내지 않음")
            return
        if SIG_LEFT_RE.search(text):
            self.hold(name, text, "전화번호가 남아 있어 보내지 않음(서명을 못 지운 글)")
            return
        if name in self.paused or not self._rate_ok(name):
            self.hold(name, text, "1분 전송 한도 초과로 멈춘 상태")
            return
        try:
            _, kind = find_chat_window_kind(name)
            if kind in BLOCKED_KINDS:
                self.hold(name, text, "이 종류(%s) 창에는 보내지 않음" % kind)
                return
            if count_chat_windows(name) > 1:
                self.hold(name, text, "같은 이름의 창이 여러 개 열려 있어 어느 쪽인지 모름 — 하나만 남겨두세요")
                return
            c = self._compose_for(name)
            if not c:
                self.hold(name, text, "창이 열려 있지 않음 — 그 사람과의 1:1 창을 열어두세요")
                return
            if get_text_length(c) > 0:
                self.hold(name, text, "입력창에 작성 중인 글이 있음")
                return
            t0 = time.perf_counter()
            mode = self._bg_mode.get(name)  # None=아직 모름, True=백그라운드 됨, False=안 됨
            if self.s.data.get("background_send", True) and mode is not False:
                if self._send_background(c, text):
                    if mode is None:
                        self.log("[방식] '%s': 백그라운드 입력 성공 — 이 창은 키보드·마우스를 안 쓰고 보냅니다" % name)
                    self._bg_mode[name] = True
                    self._record_sent(name, text, t0, "백그라운드")
                    return
                leftover = _collapse(get_text(c))
                if mode is True:
                    # 전에 백그라운드로 잘 되던 창 — 그 순간 사용자가 그 입력창에 직접 치고 있었을 가능성이 큼.
                    # 2026-12-15 실사용: 이 한 번의 실패로 Test 방을 키 입력 방식으로 영구 전환해서, 오히려 사용자
                    # 타이핑과 섞이는 방식으로 넘어갔음('ㅓ26-5 1ㄹ-ㄹ'). → 방식은 유지하고 이번 건만 보류.
                    if leftover == text:  # 남은 게 우리 문구일 때만 지움(사용자가 치던 글은 안 건드림)
                        set_text(c, "")
                    self.hold(name, text, "이번엔 확인이 안 됨(그 순간 입력창에 직접 치고 계셨던 듯) — 이번 건만 건너뜀, "
                                          "백그라운드 방식은 그대로")
                    return
                self._bg_mode[name] = False
                self.log("[방식] '%s': 백그라운드 입력이 안 됨 — 이 창은 키 입력 방식으로 보냅니다" % name)
                if leftover == text:  # 백그라운드 시도 흔적 정리
                    set_text(c, "")
                    if not wait_until_empty(c, 0.5):
                        self.hold(name, text, "백그라운드 시도 후 입력창이 안 비워짐 — 그 창 입력칸을 직접 확인해주세요")
                        return
                elif leftover:
                    self.hold(name, text, "입력창에 다른 글이 있음(직접 치고 계신 듯) — 이번 건 건너뜀")
                    return
                if kind == "1:N":
                    # 1:N은 여러 명에게 나가므로, Enter가 늦게 처리돼 이미 나갔을 가능성이 조금이라도 있으면
                    # 같은 건을 키 입력으로 다시 보내지 않음(중복 방지). 다음 건부터 키 입력 방식.
                    self.hold(name, text, "1:N 첫 백그라운드 확인 실패 — 중복 방지로 이번 건은 건너뜀, 다음 건부터 키 입력")
                    return
            self._send_typing(name, c, text, t0)
        except Exception as e:
            self.hold(name, text, "전송 실패: %s (화면 잠금 중이면 잠금 해제 후 들어오는 호가부터 다시 보냄)" % e)

    def _send_background(self, c, text):
        """포커스·키보드·마우스를 안 쓰고 창 메시지로 입력+Enter. 입력창이 비면(=전송됨) True.
        2026-12-14 사용자: "입력창 쓸 때 다른 말 쓰면 안 되는 것 같은데 다른 방법 없나" — 키 입력 방식은
        전송 순간 포커스를 가져가서 사용자가 다른 창에 치던 글이 섞임. 이 방식은 그런 간섭이 없음.
        (샌드박스에선 케이본드가 관리자 권한이라 UIPI로 막혀 시험 불가 — 관리자 권한인 전달기에서 자체 확인)"""
        place = self.guard.capture() if self._guarding() else None
        set_text(c, text)
        ok, _ = wait_for_text(c, text, timeout=0.5)
        if not ok:
            return False
        if place:
            self.guard.watch(c, place)
        post_enter(c)
        return wait_until_empty(c, timeout=1.0)

    def _send_typing(self, name, c, text, t0):
        from pywinauto.controls.hwndwrapper import HwndWrapper
        box = HwndWrapper(c)
        place = self.guard.capture() if self._guarding() else None
        if get_focused_hwnd() != c:
            box.click_input()
        box.type_keys(_TYPE_KEYS_SPECIAL.sub(r"{\1}", text), with_spaces=True, pause=0.01)
        ok, typed = wait_for_text(c, text)
        if not ok:
            box.type_keys("^a{DEL}")
            self.hold(name, text, "입력창 내용이 의도와 다름(%r) — 지우고 취소" % typed)
            return
        box.type_keys("{ENTER}")
        self._record_sent(name, text, t0, "키입력")
        if not wait_until_empty(c):
            self.log("[경고] '%s' 창에서 Enter 후에도 입력창이 비지 않음 — Enter로 전송이 안 되는 창일 수 있음" % name)
        if place:  # 이 방식은 커서를 직접 옮겨서 치므로, 다 보낸 뒤 되돌림
            self.guard.watch(c, place)

    def _record_sent(self, name, text, t0, how):
        self._sent_times.setdefault(name, []).append(time.time())
        self.stats["sent"] += 1
        self.log("[전송·%s] → %s : %s  (%dms)" % (how, name, text, (time.perf_counter() - t0) * 1000))


# ════════════════════════════════════════════════════════════════════
#  화면
# ════════════════════════════════════════════════════════════════════
def run_gui(smoke_seconds=None):
    import tkinter as tk
    from tkinter import ttk

    BOLD = ("맑은 고딕", 10, "bold")
    root = tk.Tk()
    root.geometry("%dx%d" % (min(1280, root.winfo_screenwidth() - 40), min(1010, root.winfo_screenheight() - 90)))

    btn = tk.Button(root, font=("맑은 고딕", 15, "bold"))
    btn.pack(fill="x", padx=8, pady=(8, 2))
    stats_var = tk.StringVar()
    tk.Label(root, textvariable=stats_var, anchor="w").pack(fill="x", padx=8)

    logf = tk.Frame(root)
    logf.pack(side="bottom", fill="x", padx=8, pady=(4, 8))
    lsb = tk.Scrollbar(logf)
    lsb.pack(side="right", fill="y")
    loglb = tk.Listbox(logf, height=7, font=("맑은 고딕", 9), yscrollcommand=lsb.set)
    loglb.pack(side="left", fill="both", expand=True)
    lsb.config(command=loglb.yview)

    def log(msg):
        line = "[%s] %s" % (ts(), msg)
        write_log_file(line)
        loglb.insert("end", line)
        if loglb.size() > 600:
            loglb.delete(0, loglb.size() - 600)
        loglb.see("end")

    settings = Settings()
    settings.load(log)
    engine = Engine(settings, log, can_send=True)
    root.title("케이본드 호가 전달기 — 감시: " + ", ".join("%s(%s)" % (s["room"], s["take"]) for s in settings.sources))
    state = {"master": load_master(), "master_mtime": None, "sel": None, "tick": 0}

    def universe():
        return BOND_ALIASES + state["master"]["msb"] + state["master"]["ktb"]
    try:
        state["master_mtime"] = os.path.getmtime(MASTER_PATH)
    except OSError:
        log("[경고] 종목마스터 파일이 없음: %s — 별칭만 표시" % MASTER_PATH)

    pane = tk.PanedWindow(root, orient="horizontal", sashwidth=6)
    pane.pack(fill="both", expand=True, padx=8, pady=4)
    left = tk.Frame(pane)
    right = tk.Frame(pane)
    pane.add(left, minsize=270)
    pane.add(right, minsize=600)

    # ── 왼쪽: 받는 사람 ──
    tk.Label(left, text="받는 사람  (●받기 켜짐 ○꺼짐)", font=BOLD).pack(anchor="w")
    rbtns = tk.Frame(left)
    rbtns.pack(side="bottom", fill="x", pady=(4, 0))
    rlist = tk.Listbox(left, exportselection=False, font=("맑은 고딕", 10))
    rlist.pack(fill="both", expand=True)

    # ── 오른쪽: 국고채 체크 / 회사채 조건 ──
    title_var = tk.StringVar(value="왼쪽에서 받는 사람을 고르세요")
    tk.Label(right, textvariable=title_var, font=BOLD, anchor="w").pack(fill="x")
    allf = tk.Frame(right)
    allf.pack(fill="x")

    corpf = tk.LabelFrame(right, text="회사채 (블커본드 + 막무가내 + 레드본드 방)", font=BOLD)
    corpf.pack(side="bottom", fill="x", pady=(6, 0))
    area = tk.Frame(right)
    area.pack(fill="both", expand=True)
    canvas = tk.Canvas(area, highlightthickness=0)
    csb = tk.Scrollbar(area, orient="vertical", command=canvas.yview)
    grid = tk.Frame(canvas)
    grid.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=grid, anchor="nw")
    canvas.configure(yscrollcommand=csb.set)
    canvas.pack(side="left", fill="both", expand=True)
    csb.pack(side="right", fill="y")
    canvas.bind("<Enter>", lambda e: canvas.bind_all(
        "<MouseWheel>", lambda ev: canvas.yview_scroll(int(-ev.delta / 120), "units")))
    canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

    corp_all_var = tk.IntVar()
    corp_unrated_var = tk.IntVar()
    rule_var = tk.StringVar()
    top_c = tk.Frame(corpf)
    top_c.pack(fill="x")
    tablef = tk.Frame(corpf)  # 구분표: 한 줄 = 한 구분
    tablef.pack(fill="x", padx=4)
    table = {}  # 구분 -> {"on","from","to","rating","issuers": 변수, "check","status": 위젯}
    repf = tk.Frame(corpf)
    repf.pack(fill="x", padx=4, pady=(4, 0))
    tk.Label(repf, text="만기를 적은 조건: 같은 호가는").pack(side="left")
    rep_cb = ttk.Combobox(repf, state="readonly", width=6, values=[x for _, x in REPEAT_CHOICES])
    rep_cb.pack(side="left", padx=4)
    tk.Label(repf, text="에 한 번만 보냄 (호가가 바뀌면 바로 보냄)").pack(side="left")

    def on_repeat(_=None):
        r = selected()
        if r:
            r["corp_repeat_min"] = REPEAT_CHOICES[rep_cb.current()][0]
            settings.save()
            log("'%s' 만기를 적은 조건: 같은 호가는 %s에 한 번" % (r["name"], rep_cb.get()))

    rep_cb.bind("<<ComboboxSelected>>", on_repeat)
    rep_cb.bind("<MouseWheel>", lambda e: "break")
    tk.Label(corpf, text="추가 조건 (표로 안 되는 것)   예) 28년 3월 만기 한화   /   27.1~28.6 롯데 A+ 이상   /   롯데 롯데캐피탈 제외",
             fg="#555", anchor="w").pack(fill="x", pady=(6, 0))
    entf = tk.Frame(corpf)
    entf.pack(fill="x", pady=2)
    rule_entry = tk.Entry(entf, textvariable=rule_var, font=("맑은 고딕", 10))
    rule_entry.pack(side="left", fill="x", expand=True)
    rules_lb = tk.Listbox(corpf, height=3, font=("맑은 고딕", 10), exportselection=False)
    rules_lb.pack(fill="x")

    def selected():
        return settings.get(state["sel"]) if state["sel"] else None

    def refresh_rlist():
        titles = {t for _, t, _ in list_chat_windows()}
        names = [r["name"] for r in settings.recipients]
        rlist.delete(0, "end")
        for r in settings.recipients:
            uni = set(universe())
            n = len([b for b in r["bonds"] if b in uni])
            k = len(rows_on(r)) + len(r["corp_rules"])
            ks = len([x for x in rows_on(r) if x in SHORT])
            corp = " +회사채(전체)" + (" +단기물 %d" % ks if ks else "") if r["corp_all"] else (" +회사채 %d조건" % k if k else "")
            closed = "" if r["name"] in titles else "  (창 닫힘)"
            paused = r["name"] in engine.paused
            mark = "■ 멈춤" if paused else "●" if r["enabled"] else "○"
            rlist.insert("end", "%s %s  [%d종목%s]%s" % (mark, r["name"], n, corp, closed))
            if paused:
                rlist.itemconfig("end", fg="#c62828", selectforeground="#ffd6d6")
        if state["sel"] in names:
            rlist.selection_set(names.index(state["sel"]))

    def save_and_refresh():
        settings.save()
        refresh_rlist()

    def refresh_rules():
        rules_lb.delete(0, "end")
        r = selected()
        load_table(r)
        if not r:
            return
        for rule in r["corp_rules"]:
            rules_lb.insert("end", "  %s      ← \"%s\"" % (describe_rule(rule), rule["text"]))
        corp_all_var.set(1 if r["corp_all"] else 0)
        corp_unrated_var.set(1 if r["corp_unrated"] else 0)
        mins = r.get("corp_repeat_min", REPEAT_MIN)
        rep_cb.set(dict(REPEAT_CHOICES).get(mins, "%g분" % mins))

    def rebuild_grid():
        for w in grid.winfo_children():
            w.destroy()
        r = selected()
        refresh_rules()
        if not r:
            title_var.set("왼쪽에서 받는 사람을 고르세요")
            return
        title_var.set("'%s'에게 보낼 국고채·통안채 (블커본드 방)" % r["name"])
        cols, row = 9, 0

        def section(label, codes):
            nonlocal row
            tk.Label(grid, text=label, font=BOLD, anchor="w").grid(row=row, column=0, columnspan=cols, sticky="w",
                                                                   pady=(6, 0))
            row += 1
            for i, code in enumerate(codes):
                v = tk.IntVar(value=1 if code in r["bonds"] else 0)

                def on_toggle(c=code, var=v):
                    rr = selected()
                    if not rr:
                        return
                    if var.get() and c not in rr["bonds"]:
                        rr["bonds"].append(c)
                    elif not var.get() and c in rr["bonds"]:
                        rr["bonds"].remove(c)
                    save_and_refresh()

                tk.Checkbutton(grid, text=code, variable=v, command=on_toggle, width=8, anchor="w").grid(
                    row=row + i // cols, column=i % cols, sticky="w")
            row += (len(codes) + cols - 1) // cols

        section("별칭", BOND_ALIASES)
        section("통안채(만기) — 종목마스터, 만기 안 된 %d종목" % len(state["master"]["msb"]), state["master"]["msb"])
        section("국고채 — 종목마스터, 만기 안 된 %d종목" % len(state["master"]["ktb"]), state["master"]["ktb"])

    def on_select(_=None):
        sel = rlist.curselection()
        if sel:
            state["sel"] = settings.recipients[sel[0]]["name"]
            rebuild_grid()

    rlist.bind("<<ListboxSelect>>", on_select)

    def set_all(on):
        r = selected()
        if r:
            r["bonds"] = list(universe()) if on else []
            save_and_refresh()
            rebuild_grid()

    tk.Button(allf, text="전체 선택", command=lambda: set_all(True)).pack(side="left")
    tk.Button(allf, text="전체 해제", command=lambda: set_all(False)).pack(side="left", padx=4)

    # 종목 입력칸: '26-5' 치고 Enter -> 체크 (여러 개는 띄어서: 26-5 25-10 통당 27.7.2통)
    bond_var = tk.StringVar()
    tk.Label(allf, text="   종목 입력:").pack(side="left")
    bond_entry = tk.Entry(allf, textvariable=bond_var, width=24, font=("맑은 고딕", 10))
    bond_entry.pack(side="left")

    def apply_bond_entry(on):
        r = selected()
        if not r:
            log("[종목 입력] 먼저 왼쪽에서 받는 사람을 고르세요")
            return
        found, unknown = resolve_bond_tokens(bond_var.get(), universe())
        changed = []
        for b in found:
            if on and b not in r["bonds"]:
                r["bonds"].append(b)
                changed.append(b)
            elif not on and b in r["bonds"]:
                r["bonds"].remove(b)
                changed.append(b)
        if changed:
            save_and_refresh()
            rebuild_grid()
        msg = "[종목 입력] '%s' %s: %s" % (r["name"], "체크" if on else "해제", ", ".join(changed) if changed else "바뀐 것 없음")
        already = [b for b in found if b not in changed]
        if already:
            msg += " / 이미 %s: %s" % ("체크됨" if on else "해제됨", ", ".join(already))
        if unknown:
            msg += " / 목록에 없음(만기됐거나 오타): %s" % ", ".join(unknown)
        log(msg)
        if not unknown:
            bond_var.set("")

    tk.Button(allf, text="체크", command=lambda: apply_bond_entry(True)).pack(side="left", padx=(4, 0))
    tk.Button(allf, text="해제", command=lambda: apply_bond_entry(False)).pack(side="left", padx=4)
    bond_entry.bind("<Return>", lambda e: apply_bond_entry(True))

    def on_corp_flags():
        r = selected()
        if r:
            r["corp_all"] = bool(corp_all_var.get())
            r["corp_unrated"] = bool(corp_unrated_var.get())
            save_and_refresh()

    # ── 구분표 ── 칸에 치면 0.7초 뒤(또는 Enter·다른 칸으로 가면 바로) 저장
    ON_BG, OFF_BG, BAD_BG = "#dcefdc", root.cget("bg"), "#ffd6d6"
    ANY = "전체"
    tstate = {"r": None, "loading": False, "jobs": {}}

    def paint_row(name):
        c = table[name]
        row = {k: c[k].get() for k in ("from", "to", "issuers", "exclude")}
        bad, ex_bad = False, exclude_covers([name], c["exclude"].get())
        c["exclude_w"].config(bg=BAD_BG if ex_bad else "white")
        for k in ("from", "to"):
            try:
                parse_ym_cell(row[k], end=k == "to")
                c[k + "_w"].config(bg="white")
            except ValueError:
                bad = True
                c[k + "_w"].config(bg=BAD_BG)
        on = bool(c["on"].get())
        if not bad and not ex_bad:
            try:
                row_rule(name, row)
            except ValueError:
                bad = True
                c["to_w"].config(bg=BAD_BG)
        c["check"].config(bg=ON_BG if on else OFF_BG, activebackground=ON_BG if on else OFF_BG)
        filled = any(v.strip() for v in row.values()) or c["rating"].get() != ANY
        what = "만기 확인" if bad else "전부 제외됨" if ex_bad else ""
        c["status"].config(text=what + (" (안 보냄)" if on else "") if what else
                           "체크하면 적용" if filled and not on else "", fg="#c62828" if what else "#777")

    def load_table(r):
        flush_table()
        tstate["r"], tstate["loading"] = r, True
        for name, c in table.items():
            row = (r or {}).get("corp_rows", {}).get(name, {})
            c["on"].set(1 if row.get("on") else 0)
            for k in ("from", "to", "issuers", "exclude"):
                c[k].set(row.get(k, ""))
            c["rating"].set(row["rating"] + ("" if row["rating"] == "AAA" else " 이상") if row.get("rating") else ANY)
            paint_row(name)
        tstate["loading"] = False

    def describe_row(name, row):
        rule = row_rule(name, row)
        parts = [describe_rule({**rule, "sectors": [], "mat": None, "exclude": ""})] if rule["ratings"] else []
        if rule["mat"]:
            parts.insert(0, "만기 %s~%s" % (row["from"].strip(), row["to"].strip()))
        if row_issuers(row):
            parts.append("발행사: " + "·".join(row_issuers(row)))
        if rule["exclude"]:
            parts.append("제외: " + rule["exclude"])
        return " · ".join(parts) or "조건 없이 모두"

    def commit_row(name):
        job = tstate["jobs"].pop(name, None)
        if job:
            root.after_cancel(job)
        r, c = tstate["r"], table[name]
        if tstate["loading"]:
            return
        if not r:
            if c["on"].get():
                c["on"].set(0)
                log("[회사채] 먼저 왼쪽에서 받는 사람을 고르세요")
            return
        rating = c["rating"].get().replace(" 이상", "")
        new = {"on": bool(c["on"].get()), "from": c["from"].get().strip(), "to": c["to"].get().strip(),
               "rating": "" if rating == ANY else rating, "issuers": c["issuers"].get().strip(),
               "exclude": c["exclude"].get().strip()}
        paint_row(name)
        old = r["corp_rows"].get(name, {})
        if all(new[k] == old.get(k, False if k == "on" else "") for k in new):
            return
        r["corp_rows"][name] = new
        save_and_refresh()
        if new["on"] or old.get("on"):
            try:
                what = describe_row(name, new) if new["on"] else "해제"
            except ValueError:
                what = ("이 구분이 전부 제외돼서 보내지 않음" if exclude_covers([name], new["exclude"])
                        else "만기를 읽지 못해 보내지 않음 (예: 28.3)")
            log("'%s' %s: %s" % (r["name"], name, what))

    def flush_table():
        for name in list(tstate["jobs"]):
            commit_row(name)

    def cell_changed(name):
        if tstate["loading"]:
            return
        if name in tstate["jobs"]:
            root.after_cancel(tstate["jobs"][name])
        tstate["jobs"][name] = root.after(700, lambda: commit_row(name))

    def build_table():
        for col, (text, span) in {0: ("구분", 2), 2: ("만기 (년.월)", 3), 5: ("등급", 1),
                                  6: ("발행사 (비우면 전체)", 1), 7: ("제외 (예: 신한은행, 발전자회사)", 2)}.items():
            tk.Label(tablef, text=text, fg="#555", anchor="w").grid(row=0, column=col, columnspan=span, sticky="w", padx=4)
        tablef.columnconfigure(6, weight=1, uniform="names")
        tablef.columnconfigure(7, weight=1, uniform="names")
        n = 1
        for group, lines in CORP_TABLE:
            ttk.Separator(tablef).grid(row=n, column=0, columnspan=9, sticky="ew", pady=1)
            tk.Label(tablef, text=group, font=BOLD, anchor="w").grid(row=n + 1, column=0, sticky="w", padx=(4, 10))
            n += 1
            for name, label in lines:
                c = table[name] = {"on": tk.IntVar(), "from": tk.StringVar(), "to": tk.StringVar(),
                                   "rating": tk.StringVar(value=ANY), "issuers": tk.StringVar(), "exclude": tk.StringVar()}
                commit = lambda e=None, x=name: commit_row(x)  # noqa: E731
                c["check"] = tk.Checkbutton(tablef, text=label, variable=c["on"], anchor="w", width=9, command=commit)
                c["check"].grid(row=n, column=1, sticky="w", padx=(0, 8))
                for k, col in (("from", 2), ("to", 4)):
                    c[k + "_w"] = tk.Entry(tablef, textvariable=c[k], width=7, justify="center", font=("맑은 고딕", 10))
                    c[k + "_w"].grid(row=n, column=col, padx=2, pady=1)
                tk.Label(tablef, text="~").grid(row=n, column=3)
                if name in NO_RATING_ROWS:
                    tk.Label(tablef, text="—", fg="#999").grid(row=n, column=5)
                else:
                    cb = c["rating_w"] = ttk.Combobox(tablef, textvariable=c["rating"], state="readonly", width=10,
                                                      values=[ANY, "AAA"] + [x + " 이상" for x in RATING_ORDER[1:10]])
                    cb.grid(row=n, column=5, padx=8)
                    cb.bind("<MouseWheel>", lambda e: "break")  # 휠만 굴려도 등급이 바뀌는 것 방지
                    cb.bind("<<ComboboxSelected>>", commit)
                for k, col in (("issuers", 6), ("exclude", 7)):
                    c[k + "_w"] = tk.Entry(tablef, textvariable=c[k], width=10, font=("맑은 고딕", 10))
                    c[k + "_w"].grid(row=n, column=col, sticky="ew", padx=3)
                c["status"] = tk.Label(tablef, width=17, anchor="w")
                c["status"].grid(row=n, column=8, sticky="w", padx=4)
                for k in ("from", "to", "issuers", "exclude"):
                    c[k].trace_add("write", lambda *_a, x=name: cell_changed(x))
                    c[k + "_w"].bind("<Return>", commit)
                    c[k + "_w"].bind("<FocusOut>", commit)
                n += 1

    build_table()

    def on_close():
        flush_table()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)

    def add_rule(_=None):
        r = selected()
        if not r:
            log("[회사채 조건] 먼저 왼쪽에서 받는 사람을 고르세요")
            return
        rule = parse_rule(rule_var.get())
        if not rule:
            log("[회사채 조건] 알아듣지 못했습니다: %r — 발행사/만기/등급 중 하나는 있어야 함(뺄 것은 '은행채 신한은행 제외'처럼 뒤에)" % rule_var.get())
            return
        r["corp_rules"].append(rule)
        rule_var.set("")
        save_and_refresh()
        refresh_rules()
        log("'%s' 회사채 조건 추가: %s" % (r["name"], describe_rule(rule)))

    def remove_rule():
        r = selected()
        sel = rules_lb.curselection()
        if r and sel:
            rule = r["corp_rules"].pop(sel[0])
            save_and_refresh()
            refresh_rules()
            log("'%s' 회사채 조건 삭제: %s" % (r["name"], describe_rule(rule)))

    tk.Checkbutton(top_c, text="일반채권 전부 보냄(단기물은 아래 표에서 따로)", variable=corp_all_var, command=on_corp_flags).pack(side="left")
    tk.Checkbutton(top_c, text="등급을 알 수 없는 호가도 보냄(등급 조건이 있을 때)", variable=corp_unrated_var,
                   command=on_corp_flags).pack(side="left", padx=12)
    fmt_var = tk.IntVar(value=1 if settings.data.get("corp_format", True) else 0)

    def on_format():
        settings.data["corp_format"] = bool(fmt_var.get())
        settings.save()
        log("회사채 문구: %s (모든 받는 사람)" % ("정해진 양식으로 맞춰 보냄" if fmt_var.get() else "올라온 글 그대로 보냄"))

    tk.Checkbutton(top_c, text="양식 맞춰 보냄(모두에게 공통)", variable=fmt_var, command=on_format).pack(side="right")
    tk.Button(entf, text="조건 추가", command=add_rule).pack(side="left", padx=4)
    tk.Button(entf, text="선택한 조건 삭제", command=remove_rule).pack(side="left")
    rule_entry.bind("<Return>", add_rule)

    def add_recipient():
        existing = {r["name"] for r in settings.recipients}
        cands = sorted({(kind, t) for _, t, kind in list_chat_windows()
                        if t not in settings.source_rooms and t not in existing and kind not in BLOCKED_KINDS},
                       key=lambda x: ({"1:1": 0, "1:N": 1}.get(x[0], 2), x[1]))
        if not cands:
            log("[추가] 추가할 수 있는 창이 없음 — 보낼 사람과의 1:1 창을 먼저 열어주세요")
            return
        dlg = tk.Toplevel(root)
        dlg.title("받는 사람 추가 — 지금 열려 있는 케이본드 창")
        dlg.geometry("360x420")
        tk.Label(dlg, text="보낼 대상을 고르세요(여러 개 선택 가능)\n※ 1:N·방은 여러 명에게 나가서 추가할 때 한 번 더 묻습니다",
                 justify="left").pack(anchor="w", padx=8, pady=4)
        lb = tk.Listbox(dlg, selectmode="extended", font=("맑은 고딕", 10))
        lb.pack(fill="both", expand=True, padx=8)
        for kind, t in cands:
            lb.insert("end", "%s   (%s)" % (t, kind))

        def ok():
            from tkinter import messagebox
            for i in lb.curselection():
                kind, t = cands[i]
                if kind == "방" and not messagebox.askyesno(
                        "여러 명이 있는 방", "'%s'는 여러 명이 있는 방입니다.\n여기로 보내면 방에 있는 모든 사람이 봅니다.\n\n"
                                         "그래도 받는 사람으로 추가할까요?" % t, parent=dlg):
                    continue
                if kind == "1:N" and not messagebox.askyesno(
                        "1:N 창", "'%s'는 1:N 창입니다.\n여기로 보내면 이 1:N 창에 체크된 모든 사람에게 "
                                  "각자의 1:1 메시지로 한꺼번에 나갑니다.\n"
                                  "1:N 창에서 받는 사람 체크를 바꾸면 보내는 대상도 그대로 바뀝니다.\n"
                                  "(같은 이름의 창이 두 개 이상 열려 있으면 보내지 않고 건너뜁니다)\n\n"
                                  "그래도 받는 사람으로 추가할까요?" % t, parent=dlg, default=messagebox.NO):
                    continue
                settings.recipients.append({"name": t, "enabled": True, "bonds": [], "corp_all": False,
                                            "corp_unrated": False, "corp_rows": {}, "corp_rules": []})
                log("받는 사람 추가: %s — 종목은 전부 해제 상태, 오른쪽에서 체크하세요" % t)
                state["sel"] = t
            save_and_refresh()
            rebuild_grid()
            dlg.destroy()

        tk.Button(dlg, text="추가", command=ok).pack(pady=6)
        lb.bind("<Double-Button-1>", lambda e: ok())

    def remove_recipient():
        r = selected()
        if r:
            settings.recipients.remove(r)
            log("받는 사람 삭제: %s" % r["name"])
            state["sel"] = None
            save_and_refresh()
            rebuild_grid()

    def toggle_recipient():
        r = selected()
        if r and r["name"] in engine.paused:  # 한도 초과로 멈춘 사람이면 끄지 않고 다시 보내기
            engine.resume(r["name"])
            refresh_rlist()
        elif r:
            r["enabled"] = not r["enabled"]
            log("'%s' 받기 %s" % (r["name"], "켜짐" if r["enabled"] else "꺼짐"))
            save_and_refresh()

    tk.Button(rbtns, text="추가", command=add_recipient).pack(side="left")
    tk.Button(rbtns, text="삭제", command=remove_recipient).pack(side="left", padx=4)
    tk.Button(rbtns, text="받기 켜기/끄기", command=toggle_recipient).pack(side="left")

    def refresh_button():
        if engine.enabled:
            btn.config(text="전송 ON   (누르면 OFF)", bg="#2e7d32", fg="white", activebackground="#1b5e20")
        else:
            btn.config(text="전송 OFF   (누르면 ON)", bg="#757575", fg="white", activebackground="#616161")

    def toggle():
        engine.set_enabled(not engine.enabled)
        refresh_button()

    btn.config(command=toggle)
    refresh_button()
    log("시작 — 전송은 OFF로 시작합니다. 종목마스터: 국고채 %d종목, 통안채 %d종목"
        % (len(state["master"]["ktb"]), len(state["master"]["msb"])))
    if not is_admin():
        log("[경고] 관리자 권한이 아님 — ON이 거부됩니다(감지·로그는 됨)")

    def load_ratings():
        try:
            if RATINGS.refresh():
                log("인포맥스 신용등급 %d종목 읽음 (조회일 %s)" % (len(RATINGS.by_isin), RATINGS.asof))
                try:
                    old = (datetime.date.today() - datetime.date.fromisoformat(RATINGS.asof)).days
                except ValueError:
                    old = 0
                if old > 7:
                    log("[알림] 신용등급이 %d일 전 것입니다 — update_ratings.py를 실행하면 새로 받습니다" % old)
        except Exception as e:
            log("[경고] 신용등급 파일을 못 읽음: %s" % e)

    load_ratings()
    if not RATINGS.by_isin:
        log("[알림] 신용등급 파일이 없음 — 호가에 적힌 등급만 봅니다(update_ratings.py로 받을 수 있음)")

    def tick():
        try:
            engine.poll()
        except Exception as e:
            log("[오류] %s" % e)
        state["tick"] += 1
        if state["tick"] % 7 == 0:
            refresh_rlist()
            load_ratings()
            try:
                m = os.path.getmtime(MASTER_PATH)
                if m != state["master_mtime"]:
                    state["master_mtime"], state["master"] = m, load_master()
                    log("종목마스터 갱신 감지 — 국고채 %d종목, 통안채 %d종목으로 다시 읽음"
                        % (len(state["master"]["ktb"]), len(state["master"]["msb"])))
                    rebuild_grid()
            except OSError:
                pass
        refresh_button()
        s = engine.stats
        stats_var.set("인식 %d · 전송 %d · 보류 %d · 받을 사람 없음 %d" % (s["detected"], s["sent"], s["held"], s["noone"])
                      + (" · ■ 한도 초과로 멈춤: " + ", ".join(sorted(engine.paused)) if engine.paused else ""))
        root.after(POLL_MS, tick)

    if settings.recipients:
        state["sel"] = settings.recipients[0]["name"]
    refresh_rlist()
    rebuild_grid()
    root.after(10, tick)
    if smoke_seconds:
        root.after(int(smoke_seconds * 1000), root.destroy)
    root.mainloop()


# ════════════════════════════════════════════════════════════════════
#  개발용: 자체 테스트 / replay
# ════════════════════════════════════════════════════════════════════
SELFTEST_CASES = [
    ("26-8 625- 20억", ["26-8 625- 20억"]), ("26-8 625 팔자 30억", ["26-8 625- 30억"]),
    ("19-4 895- 40", ["19-4 895- 40억"]), ("21-11 165- 30 동", ["21-11 165- 30억"]),
    ("22-11 545 팔자 2억 (언더 2.2)", ["22-11 545- 2억"]),
    ("26-8 625/63셋 팔자 30억", ["26-8 625 63세트- 30억"]), ("26-8 625 63 셋팔자 50억", ["26-8 625 63세트- 50억"]),
    ("26-7 765 77-", ["26-7 765 77세트-"]), ("26-8 625/63- 10", ["26-8 625 63세트- 10억"]),
    ("21-2 645 65+ 30", ["21-2 645 65세트+ 30억"]), ("26-5 61 615 세트팔자", ["26-5 61 615세트-"]),
    ("25-10 80 805+", ["25-10 80 805세트+"]), ("25-10 795 100 사자", []),
    ("26-8 625+ 26-5 61+", ["26-8 625+", "26-5 61+"]),
    ("통당 775 팔고 구통 76 사자", ["통당 775- 구통 76+ 교체"]), ("통당 775- 구통 76+ 교체", ["통당 775- 구통 76+ 교체"]),
    ("국당 715-", ["국당 715-"]), ("국전  73  사자   10억  단위", ["국전 73+ 10억"]), ("국전 72- 20억", ["국전 72- 20억"]),
    ("국당 72 팔고 국전 73 사자", ["국당 72- 국전 73+ 교체"]), ("국전전 73 사자", []), ("한국전력 73 사자", []), ("국당 국전 사자 관심", []),
    ("구구통 685+", ["구구통 685+"]), ("삼통 70- 30억", ["삼통 70- 30억"]), ("구삼통 72 725세트-", ["구삼통 72 725세트-"]),
    ("23-10 +2원팔자", ["23-10 +2원 팔자"]), ("16-8 +1.5원 팔자", ["16-8 +1.5원 팔자"]),
    ("26-8 팔고 26-2 사는 교체 -0.5 자툴", ["26-8 팔고 26-2 사는 교체 -0.5 자툴"]),
    ("26-2 매도 & 26-8 매수 교체 10억", ["26-2 매도 & 26-8 매수 교체 10억"]),
    ("26-8 625- 자툴 ㅎㅈ", ["26-8 625 거래"]), ("26-8 625+ 30ㅎㅈ", ["26-8 625 거래"]),
    ("625+ ㅎㅈ", []), ("ㅎㅈ", []),
    ("27.6.25(금) 대한항공107-2(A/positive) 팔자 민:4.127 (끝0.25) -7원 4.21",
     ["27.6.25(금) 대한항공107-2(A/positive) 팔자 민:4.127 (끝0.25) -7원 4.21"]),
    ("28.2.5(토)산금(민3.888%/끝.74원)-1원팔자 3.900%", ["28.2.5(토)산금(민3.888%/끝.74원)-1원팔자 3.900%"]),
    ("10/1 큐브반포제오차 (삼성물산 공모ABS) 800억 3.45 매도", ["10/1 큐브반포제오차 (삼성물산 공모ABS) 800억 3.45 매도"]),
    ("28.2.10(목) 신한카드2162 (민4.023 끝.23 AA+) 언더 2 팔거나 교체 가능",
     ["28.2.10(목) 신한카드2162 (민4.023 끝.23 AA+) 언더 2 팔거나 교체 가능"]),
    ("27.4.23(금) 하나카드259-3 (민3.94 / .57 AA0) +2원(3.899)-", ["27.4.23(금) 하나카드259-3 (민3.94 / .57 AA0) +2원(3.899)-"]),
    ("28 05 12 우리카드(민 4.076, 평일 0.5)...민-1팔자", ["28 05 12 우리카드(민 4.076, 평일 0.5)...민-1팔자"]),
    # 통안채 만기 표기(2026-12-14 블커본드·막무가내 실데이터)
    ("28.3.3통 팔자", ["28.3.3통 팔자"]), ("28.3.3 통안 68+ 100", ["28.3.3통 68+ 100억"]),
    ("27.9.3통 +1원 사자", ["27.9.3통 +1원 사자"]),
    ("통안 27.7.9  민평 사자,  통안 27.9.3  민평 사자", ["통안 27.7.9 민평 사자, 통안 27.9.3 민평 사자"]),
    ("27.12.1통 +1원 3.616% 팔자", ["27.12.1통 +1원 3.616% 팔자"]), ("27.12.1통 +1원 팝니다", ["27.12.1통 +1원 팝니다"]),
    ("27.7.2 통 매수 관심", ["27.7.2 통 매수 관심"]), ("27.12.1통 호가 잇나여?", []), ("27.3월통안 사자", []),
    ("27.9.3통 매도 있으실까요?", []), ("27.10.2통 매수잇나요 ?", []), ("28.7.21 가나금융지주 매도 있나요", []), ("28.7.21 가나금융지주 팔자호가 찾습니다", []),
    ("26-3- // 26-9+ 교체 1세트 또는 60억 반대 있으실까요?", []), ("26-13 / 26-6 교체 호가 있으실까요", []), ("28.7.21 가나은행 CD 매수 있으세요?", []),
    ("28.7.21 가나은행 (민3.9, 이자있음) 100억 있습니다 팔자", ["28.7.21 가나은행 (민3.9, 이자있음) 100억 있습니다 팔자"]), ("26-5 57 사자 매도 있으신가요?", ["26-5 57+"]),
    ("28.10.30(월) 통영에코파워6-2 팔자(민4.446/끝.10/A+)", ["28.10.30(월) 통영에코파워6-2 팔자(민4.446/끝.10/A+)"]),
    ("국주 24-09 24-10 24-11 사자", []), ("잔존만기 1년 저쿠폰 사자", []), ("25-3 40억 팔자", []),
    ("26-8 매도 있으실까요?", []), ("3년 카드캐 사자", []), ("신종사자 (aa-이상 ,50억 이상)", []),
    (".  3선 715/795/105 이론가 103.14 저평1틱  10선 320/355 이론가 105.29", []),
]

RULE_CASES = [
    ("카드, 캐피탈", "발행사: 카드·캐피탈"),
    ("28년 3월 만기 카드채", "발행사: 카드 · 만기: 2028.03"),
    ("27.1~28.6 캐피탈 AA- 이상", "발행사: 캐피탈 · 만기: 2027.01~2028.06 · 등급: AA- 이상"),
    ("A+ 카드", "발행사: 카드 · 등급: A+"),
    ("카드 AA-, A+", "발행사: 카드 · 등급: AA-, A+"),
    ("2028-03 캐피탈", "발행사: 캐피탈 · 만기: 2028.03"),
    ("28년 은행채", "구분: 은행채 · 만기: 2028.01~2028.12"),
    ("공사채", "구분: 공사채 전체"),
    ("공사채 전체", "구분: 공사채 전체"),
    ("공사채 RW 제로 28년", "구분: RW 제로 · 만기: 2028.01~2028.12"),
    ("RW0", "구분: RW 제로"),
    ("발전자회사 AAA", "구분: 발전자회사 · 등급: AAA"),
    ("특은채, 카드", "구분: 특은채 · 발행사: 카드"),
    ("기업은행", "발행사: 기업은행"),
    ("조건부자본증권", "구분: 조건부자본증권"),
    ("산금 조건부 27년", "구분: 산금 중 조건부자본증권만 · 만기: 2027.01~2027.12"),
    ("은행채, 조건부", "구분: 은행채·조건부자본증권"),
    ("A 이하", "등급: A 이하"),
    ("CP", "구분: CP"), ("전단채, CP", "구분: 전단채·CP"), ("가나카드 CP", "구분: 가나카드의 CP만"), ("은행 CD 27년", "구분: 은행채의 CD만 · 만기: 2027.01~2027.12"),
]


def run_selftest():
    bad = 0
    for msg, exp in SELFTEST_CASES:
        got = [i["text"] for i in classify(msg)]
        if got != exp:
            bad += 1
            print("FAIL classify", repr(msg), "got", got, "expected", exp)
    lines = ["딜러A (15:15:54) : ", "26.10.31(토) KB지주49-2 (민3.212 .30/AAA) 팔자 +0.5원 3.198% [OO증권 00-0000-0000]",
             "누군가님이 입장하셨습니다.", "bgc 딜러B (15:16:17) : 23-6 매수호가 잇나요  (bgc 0000-0000)",
             "딜러C (15:16:15) : 통당 77+ 추가 [OO증권 0000-0000]",
             "딜러D (15:29:34) : 철도공사286(31.8.4, 월) 팔자(민 3.906%, 0.83원)  <OO증권 0000-0000>"]
    got = [(m["sender"], [i["text"] for i in classify(m["body"])]) for m in group_messages(lines)]
    exp = [("딜러A", ["26.10.31(토) KB지주49-2 (민3.212 .30/AAA) 팔자 +0.5원 3.198%"]), ("bgc 딜러B", []),
           ("딜러C", ["통당 77+"]), ("딜러D", ["철도공사286(31.8.4, 월) 팔자(민 3.906%, 0.83원)"])]
    if got != exp:
        bad += 1
        print("FAIL grouping/signature", got)
    for text, exp_desc in RULE_CASES:
        rule = parse_rule(text)
        d = describe_rule(rule) if rule else None
        if d != exp_desc:
            bad += 1
            print("FAIL parse_rule", repr(text), "got", d, "expected", exp_desc)
    attrs = [(m, corp_attrs(m)) for m in ["신한캐피탈522-2(28.10.20(금) 민4.129,AA-) 팔자",
                                            "28 05 12 우리카드(민 4.076)...민-1팔자", "29.10.5(금) 하나카드 (민4.098 / .85) 팔자",
                                            "27.6.25(금) 대한항공107-2(A/positive) 팔자", "28.6.5 지에스리테일36-2(월 민4.023..16 aa) 팔자",
                                            "27.5.14(금) 중금채(~AG81) (민평 3.854%) 팔자"]]
    exp_attrs = [((2028, 10), "AA-"), ((2028, 5), None), ((2029, 10), None), ((2027, 6), "A"), ((2028, 6), "AA"),
                 ((2027, 5), None)]
    for (m, a), (eym, er) in zip(attrs, exp_attrs):
        if (a["ym"], a["rating"]) != (eym, er):
            bad += 1
            print("FAIL corp_attrs", repr(m), a)
    card = classify("28.3.20(월) 신한카드2200 (민4.0, AA+) 팔자")[0]
    cap = classify("28.3.20(월) 우리금융캐피탈503-2 (민4.1) 팔자")[0]
    r = {"enabled": True, "bonds": ["26-8"], "corp_all": False, "corp_unrated": False,
         "corp_rules": [parse_rule("28년 3월 만기 카드채 AA- 이상")]}
    checks = [recipient_wants(r, classify("26-8 625- 20억")[0]), not recipient_wants(r, classify("26-5 61-")[0]),
              recipient_wants(r, classify("통당 775 팔고 26-8 63 사자")[0]),
              recipient_wants(r, card), not recipient_wants(r, cap),
              not recipient_wants(r, classify("28.4.20(월) 신한카드2200 (민4.0, AA+) 팔자")[0]),
              not recipient_wants(r, classify("28.3.20(월) 신한카드2200 (민4.0, A+) 팔자")[0]),
              not recipient_wants(r, classify("28.3.20(월) 신한카드2200 (민4.0) 팔자")[0]),
              recipient_wants(dict(r, corp_unrated=True), classify("28.3.20(월) 신한카드2200 (민4.0) 팔자")[0]),
              recipient_wants(dict(r, corp_rules=[], corp_all=True), cap),
              not recipient_wants(dict(r, enabled=False), classify("26-8 625- 20억")[0]),
              source_takes("국고", classify("26-8 625- 20억")[0]) and not source_takes("국고", cap)
              and source_takes("회사채", cap) and not source_takes("회사채", classify("26-8 625- 20억")[0])]
    if not all(checks):
        bad += 1
        print("FAIL routing", checks)
    # 입력창이 늦게 채워지는 상황(2026-12-14 실사용 버그) 시뮬레이션
    g = globals()
    orig = g["get_text"]
    try:
        seq = iter(["", "2", "26-3", "26-3 65"])
        g["get_text"] = lambda h: next(seq, "26-3 65+")
        slow_ok = wait_for_text(0, "26-3 65+", timeout=1)[0]
        seq2 = iter(["", "2", "27"])
        g["get_text"] = lambda h: next(seq2, "27")
        t = time.time()
        wrong_ok = wait_for_text(0, "26-3 65+", timeout=1)[0]
        fail_fast = time.time() - t < 0.5
    finally:
        g["get_text"] = orig
    if not (slow_ok and not wrong_ok and fail_fast):
        bad += 1
        print("FAIL wait_for_text", slow_ok, wrong_ok, fail_fast)
    # 통안채 종목 인식/라우팅
    msb_items = classify("통안 27.7.9 민평 사자, 통안 27.9.3 민평 사자")
    tong = classify("28.10.30(월) 통영에코파워6-2 팔자(민4.446/끝.10/A+)")[0]
    if not (msb_items[0]["bonds"] == ["27.7.9통", "27.9.3통"] and not msb_items[0]["corp"]
            and classify("28.3.3 통안 68+ 100")[0]["bonds"] == ["28.3.3통"] and tong["corp"]
            and recipient_wants(dict(r, bonds=["27.9.3통"]), msb_items[0])
            and source_takes("국고", msb_items[0])):
        bad += 1
        print("FAIL msb routing", msb_items, tong)
    master = load_master()
    if master["msb"] and not all(re.fullmatch(MSB_LABEL_PAT, x) for x in master["msb"]):
        bad += 1
        print("FAIL master msb labels", master["msb"][:5])

    # 백그라운드 전송: 되는 창 / 글자는 들어가는데 Enter가 안 먹는 창 / 글자 자체가 거부되는 창
    eng = Engine(Settings(path=os.devnull), lambda m: None, can_send=False)
    box = {"t": ""}
    saved = {k: g[k] for k in ("set_text", "get_text", "get_text_length", "post_enter")}
    try:
        g["get_text"] = lambda h: box["t"]
        g["get_text_length"] = lambda h: len(box["t"])
        g["set_text"] = lambda h, t: box.__setitem__("t", t)
        g["post_enter"] = lambda h: box.__setitem__("t", "")
        bg_ok = eng._send_background(1, "26-3 65+")
        box["t"] = ""
        g["post_enter"] = lambda h: box.__setitem__("t", box["t"] + "\r\n")
        bg_enter_fail = not eng._send_background(1, "26-3 65+")
        box["t"] = ""
        g["set_text"] = lambda h, t: None
        t = time.time()
        bg_settext_fail = not eng._send_background(1, "26-3 65+") and time.time() - t < 1.0
    finally:
        g.update(saved)
    if not (bg_ok and bg_enter_fail and bg_settext_fail):
        bad += 1
        print("FAIL background send", bg_ok, bg_enter_fail, bg_settext_fail)

    # 2026-12-15 회귀: 전에 백그라운드로 되던 창이 한 번 실패(사용자가 그 순간 직접 입력) → 방식 유지, 그 건만 보류,
    # 키 입력으로 넘어가지 않음, 사용자 글은 안 지움
    eng2 = Engine(Settings(path=os.devnull), lambda m: None, can_send=False)
    eng2._bg_mode["[채권] Test"] = True
    eng2._compose_for = lambda name: 1
    typed_calls = []
    eng2._send_typing = lambda *a: typed_calls.append(a)
    box2 = {"t": ""}
    saved = {k: g[k] for k in ("set_text", "get_text", "get_text_length", "post_enter", "find_chat_window_kind",
                               "count_chat_windows")}
    try:
        g["find_chat_window_kind"] = lambda t: (1, "방")
        g["count_chat_windows"] = lambda t: 1
        g["get_text"] = lambda h: box2["t"]
        g["get_text_length"] = lambda h: len(box2["t"])
        g["set_text"] = lambda h, t: box2.__setitem__("t", t + "ㅓ" if t else "")  # 사용자 키가 끼어든 상황
        g["post_enter"] = lambda h: None
        eng2.send("[채권] Test", "26-5 61-")
    finally:
        g.update(saved)
    if not (eng2._bg_mode["[채권] Test"] is True and not typed_calls and eng2.stats["held"] == 1
            and box2["t"] == "26-5 61-ㅓ"):
        bad += 1
        print("FAIL transient background failure", eng2._bg_mode, typed_calls, eng2.stats, box2)

    # 채권 구분(2026-12-16): 줄임말 포함, 이름이 비슷한 다른 발행사는 제외
    P, Z, G_, T, B = "공사채 전체", "RW 제로", "발전자회사", "특은채", "은행채"
    for names, exp in [
            ("장학재단 한국장학재단 장학채 중벤공 중진공 중소벤처기업진흥채권 예금보험공사 예보채 예보 주택금융공사MBS 주금공MBS 주금공 주금 MBS "
             "토지주택채권 토지주택 토주공 토주 LH LH공사 한국해양진흥공사 해진공 해양진흥 한국광해광업공단 광해공단 광업공단 "
             "자산관리공사 한국자산관리공사 캠코 자산관리 광물자원공사 광물공 광물자원", {P, Z}),
            ("한국수력원자력 한수원 남동발전 한국서부발전 중부발전 남부발전 동서발전 남동발 서부발", {P, G_}),
            ("한국전력 한전 도로공사 도공 철도공사 국가철도 지역난방공사 한난 가스공사 가공 수자원공사 수공 인천도시공사 인도공 부도공 "
             "경기주택 GH SH공사 인국공 항만공사 주택도시보증공사 허그 경남개발공사 부산교통공사", {P}),
            ("산금 산금채 산금E88 산업금융채권 산업은행 중금 중금채 중금G27 기업은행 IBK기업은행 중소기업은행 수출입 수출입은행 수은채 농금 농금채 "
             "농금은행 농업금융채권 농협은행 수금 수산금융채권 수협은행", {T}),
            ("국민은행 신한은행 신한채 하나채 우리은행채 하나은행 SC은행 스탠다드차타드은행 부산은행 경남은행 아이엠뱅크 iM뱅크", {B}),
            ("신한카드 국민카드 비씨카드 국카 KB국카 삼카 현카", {"여전채 전체", "카드채"}),
            ("산은캐피탈 산은캐 IBK캐피탈 IBK캐 아이비케이캐피탈 하나캐피탈 메리츠캐 우금캐 현대커머셜 현커", {"여전채 전체", "캐피탈채"}),
            ("연합자산관리 농금지주 농협금융지주 하나금융지주 "
             "통영에코파워 한화에너지 SK가스 코오롱인더스트리 부산시채권 국주 LG에너지솔루션", set())]:
        for nm in names.split():
            for txt in ("28.1.15(금) %s (민3.9 끝.5 AAA) 팔자" % nm, "%s(28.1.15, 금) 팔자" % nm):
                got = corp_sectors(txt)
                if got != exp:
                    bad += 1
                    print("FAIL corp_sectors", txt, got, exp)
    for txt, exp in [("28.9.12 가나케미칼54-2 (AAA/은행보증) 팔자", set()), ("26.12.24 가나제일차(우리은행) 팔자", set()),
                     ("12/30 경남은행 CD 3.35% 매도", {"CD"}), ("27.1.15 신한은행 (민3.7) CD FRN 팔자", {B}),
                     ("27.3.9(화) 산금조건부(상) (민3.933) 팔자", {COCO}), ("27.3.9 산금 조건부 팔자", {COCO}),
                     ("27.2.17 하나은행조건부(상/후) (AA0) 팔자", {COCO}), ("28.1.1 신한은행24-02-이-영구10갑(신종) 팔자", {COCO}),
                     ("28.1.1 농업금융채권(은행)2021-04이-B(신종) 팔자", {COCO}), ("28.1.1 국민은행43-08(후) 팔자", {COCO}),
                     ("28.1.1 하나금융지주조건부자본증권(상)1(후) 팔자", {COCO}), ("28.1.1 iM금융지주11(신종-영구-5콜) 팔자", {COCO}),
                     ("28.1.1 중소기업은행(신)2112이5A-24 팔자", {T}), ("31.5.30(금) 신한투자증권3(후) 팔자", set()),
                     ("27.6.27 에스케이온신종 팔자", set()), ("28.1.1 메리츠금융지주신종자본증권10 팔자", set()),
                     ("28.1.1 한국투자금융지주신종자본증권38 팔자", set()), ("28.1.1 지역난방공사신종자본증권2 팔자", {P}),
                     ("27.4.9 산금 팔고 28.1.2 하나은행 사자 교체", {T, B})]:
        if corp_sectors(txt) != exp:
            bad += 1
            print("FAIL corp_sectors", txt, corp_sectors(txt), exp)
    for rtxt, txt, exp in [("공사채", "28.1.15 한전1100 팔자", True), ("공사채 RW 제로", "28.1.15 한전1100 팔자", False),
                           ("공사채 RW 제로", "28.1.15 캠코 팔자", True),
                           ("28년 여전채", "28.1.15 국카400 팔자", True), ("28년 여전채", "28.1.15 하나은행 팔자", False), ("28년 RW 제로", "29.1.15 캠코 팔자", False),
                           ("특은채, 카드", "28.1.15 가나카드 팔자", True), ("특은채, 카드", "28.1.15 하나은행 팔자", False),
                           ("특은채", "27.3.9 산금조건부 팔자", False), ("조건부자본증권", "27.3.9 산금조건부 팔자", True),
                           ("산금 조건부", "27.3.9 산금 팔자", False), ("산금 조건부", "27.3.9 산금조건부 팔자", True),
                           ("산금 조건부", "27.2.17 하나은행조건부 팔자", False),
                           ("은행채 조건부", "27.2.17 하나은행조건부 팔자", True),
                           ("은행채 조건부", "27.3.9 산금조건부 팔자", False)]:
        if rule_matches(parse_rule(rtxt), classify(txt)[0], False) != exp:
            bad += 1
            print("FAIL sector rule", rtxt, txt)

    # 단기물 따로(2026-12-16 사용자: "전단채, 예담, CD, CP는 따로 분류")
    for txt, exp in [("26.12.23 가나지주(A1)CP 50*2 팔자 3.33%", "CP"), ("27.11.15 가나 시피 100억 4.09% 팔자", "CP"), ("27/1/22 가나증권CP 50*4장 매도", "CP"),
                     ("26.12.21 가나공사 CP 100*2 3.35/36 매도", "CP"), ("26.12.18 가나증권 전단채 100억 추팔", "전단채"),
                     ("12.17만기 가나증권 전단 300억 KRZS000000A0 팔자", "전단채"), ("[A1 ABSTB] 27.01.14 만기 가나제일차(A1) 100억원 4.12% 팔자 - 유동화(카드사 : 다라카드", "전단채"),
                     ("12.24 농협은행 CD 50*2장 3.35% 팔자", "CD"), ("12/17 하나시디 50*2장 매도", "CD"), ("12/30만기 경남 씨디 50억 3.40/41 팔자", "CD"),
                     ("27.4.24 국은CD 팔자", "CD"), ("27.1.20 가나제일차 100억 3.5% 팔자 (우리은행 정기예금 ABCP)", "예담"), ("27.3.15 예담 100억 사자", "예담"),
                     ("27.1.15(금) 신한은행(변고정) (민3.727,끝.44,CD FRN) 팔자", None), ("28.6.27 가나캐피탈206-2 FRN (민3.625/끝전.70/CD91+37) 팔자", None),
                     ("27.3.9 기업은행 (FRN 민 3.794/.8) 민+4원 3.654% 팔자 (1CD+31.4bp수준)", None), ("27.2.20 중금 (FRN 1mCD+17bp, 민3.695) 팔자", None),
                     ("28.3.8 하나은행(~e97) 팔고 CP 사자", None), ("28.1.15 예금보험공사 팔자", None)]:
        its = classify(txt)
        got = [short_types(i["text"]) for i in its]
        if got != [{exp} if exp else set()] or (exp and (corp_sectors(txt) != {exp} or its[0]["text"] != txt or tidy_corp(txt) != txt)):
            bad += 1
            print("FAIL 단기물", txt, got, corp_sectors(txt), tidy_corp(txt))
    for txt in ("3개월 시디 사자", "삼월 예담사자", "27.1월 cd 사자", "1년 증권사 CP 사자관심"):  # 만기일 없는 수요 글
        if classify(txt):
            bad += 1
            print("FAIL 단기물 수요 글", txt)
    d0 = datetime.date(2026, 12, 16)
    got = [short_ym(x, d0) for x in ("12/30 경남CD 팔자", "12.24 농협은행 CD 팔자", "1/14 가나 CP 팔자", "27/6/25 가나CP 팔자", "가나CP 3.30 팔자")]
    if got != [(2026, 12), (2026, 12), (2027, 1), (2027, 6), None]:
        bad += 1
        print("FAIL 단기물 만기", got)
    CPQ, CDQ, BQ = "27.4.23 우리카드 CP 50억 4.0% 팔자", "27.4.27 국민은행 CD 50억 팔자", "27.4.23 우리카드200 팔자"
    for who, exp in [({"corp_all": True}, [0, 0, 1]), ({"corp_rows": {"CP": {"on": True}}}, [1, 0, 0]), ({"corp_rows": {"CD": {"on": True, "to": "27.3"}}}, [0, 0, 0]),
                     ({"corp_rows": {"CD": {"on": True, "from": "27.4"}}}, [0, 1, 0]), ({"corp_rows": {"은행채": {"on": True}, "여전채 전체": {"on": True}}}, [0, 0, 1]),
                     ({"corp_rows": {"CP": {"on": True, "exclude": "카드"}}}, [0, 0, 0]), ({"corp_rows": {"CP": {"on": True, "issuers": "우카, 신한"}}}, [1, 0, 0]),
                     ({"corp_rules": [parse_rule("우리카드")]}, [0, 0, 1]), ({"corp_rules": [parse_rule("우리카드 CP")]}, [1, 0, 0]),
                     ({"corp_rules": [parse_rule("신한카드 CP")]}, [0, 0, 0]), ({"corp_rules": [parse_rule("은행 CD")]}, [0, 1, 0]),
                     ({"corp_rules": [parse_rule("27년")]}, [0, 0, 1]), ({"corp_rules": [parse_rule("CP, 우리카드")]}, [1, 0, 1])]:
        rr = {"enabled": True, "bonds": [], "corp_all": False, "corp_unrated": False, "corp_rules": [], "corp_rows": {}, **who}
        got = [int(bool(recipient_wants(rr, classify(x)[0]))) for x in (CPQ, CDQ, BQ)]
        if got != exp:
            bad += 1
            print("FAIL 단기물 조건", who, got, "기대", exp)
    mix = split_corp("26.12.23 가나지주(A1)CP 50*2 팔자 28.1.3 다라금융30-3 (민4.0, 끝.5) 팔자")
    if [sorted(corp_sectors(x)) for x in mix] != [["CP"], []]:
        bad += 1
        print("FAIL 단기물 섞인 글", mix)

    # 인포맥스 등급으로 채우기(2026-12-16). 회사·종목은 가짜
    rt = Ratings(path=os.devnull)
    for row in [("KR6000000A11", "가나캐피탈228-3", "2028-04-18", "A+", "무보증", "선순위"),
                ("KR6000000A12", "가나캐피탈230-1", "2028-05-02", "A+", "무보증", "선순위"),
                ("KR6000000A13", "가나캐피탈신종자본증권9", "2050-05-02", "A-", "무보증", "후순위"),
                ("KR6000000B11", "다라케미칼54-2", "2028-09-12", "AAA", "일반보증", "선순위"),
                ("KR6000000B12", "다라케미칼55-1", "2029-01-12", "AA-", "무보증", "선순위"),
                ("KR6000000C11", "케이비가나카드410-3", "2027-08-30", "AA+", "무보증", "선순위"),
                ("KR6000000E11", "산업금융채권26신이0300-0309-1", "2027-03-09", "AAA", "무보증", "선순위"),
                ("KR6000000F11", "에스케이303-2", "2027-06-09", "AA+", "무보증", "선순위"),
                ("KR6000000D11", "마바증권3(후)", "2031-05-30", "AA-", "무보증", "후순위"),
                ("KR6000000D12", "마바증권2501-1", "2028-05-30", "AA0", "무보증", "선순위")]:
        rt.add(*row)
    for txt, exp in [("28.4.18(화) 가나캐피탈228-3 (민4.5 끝.7) 팔자", "A+"), ("28 04 18 가나캐(민 4.5) 팔자", "A+"),
                     ("가나캐피탈228-3(28.4.18, 화) 팔자", "A+"), ("29.7.7 가나캐피탈240-1 팔자", "A+"),   # 새 종목 -> 발행사 등급
                     ("28.9.12 다라케미칼54-2 팔자", "AAA"), ("29.1.12 다라케미칼 팔자", "AA-"), ("29.9.9 다라케미칼60(은행보증) 팔자", None),
                     ("27.8.30(월) 가나카드410-3 (민3.99) +2원 팔자", "AA+"), ("27.8.30 KB가나카드410-3 팔자", "AA+"),
                     ("31.5.30(금) 마바증권3(후) 팔자", "AA-"), ("28.5.30 마바증권 팔자", "AA"), ("26.12.30 마바증권 CP 100억 팔자", None),
                     ("27.9.9 처음보는회사 팔자", None),
                     ("27.3.9(화) 산금 조건부(상) 팔자(민3.9)", None), ("27.3.9(화) 산금 팔자", "AAA"), ("27.3.9 산금E88 팔자", "AAA"),
                     ("27.6.9(수)SK303-2[민4.1] 50억 팔자", "AA+"), ("가나캐피탈신종 KR6000000A13 150억 팔자", "A-")]:
        if rt.lookup(txt) != exp:
            bad += 1
            print("FAIL rating lookup", txt, rt.lookup(txt), exp)

    # 여전채 구분 + 구분표(2026-12-16)
    for txt, exp in [("27.8.30 현카857-2 팔자", "카드채"), ("30.3.20(수) KB국카 461-1 팔자", "카드채"), ("27.1.25(월) 만기 메리츠캐 (민4.18% 0.4) 팔자", "캐피탈채"),
                     ("27.11.10 현대커머셜560-1 팔자", "캐피탈채"), ("27.3.26 알씨아이파이낸셜 122팔자", "캐피탈채"),
                     ("26.12.17 신한카드 CP 50*2 팔자", None), ("28.3.8 하나은행(~e97) 팔고 캐피탈로 교체", None), ("28.3.8 쏘카3 팔자", None)]:
        got = corp_sectors(txt) & {"여전채 전체", "카드채", "캐피탈채"}
        if got != ({"여전채 전체", exp} if exp else set()):
            bad += 1
            print("FAIL 여전채", txt, got)
    for row, txt, exp in [({}, "28.3.20 신한카드2200 (AA+) 팔자", True), ({"on": False}, "28.3.20 신한카드2200 (AA+) 팔자", False),
                          ({"from": "28.1", "to": "28.6"}, "28.3.20 신한카드2200 팔자", True), ({"from": "28.4"}, "28.3.20 신한카드2200 팔자", False),
                          ({"to": "28"}, "28.12.20 신한카드2200 팔자", True), ({"to": "27"}, "28.3.20 신한카드2200 팔자", False),
                          ({"from": "28.13"}, "28.3.20 신한카드2200 팔자", False), ({"from": "29.1", "to": "28.1"}, "28.3.20 신한카드2200 팔자", False),
                          ({"from": "28.1"}, "신한카드2200 팔자", False),
                          ({"rating": "AA"}, "28.3.20 신한카드2200 (AA+) 팔자", True), ({"rating": "AA"}, "28.3.20 신한카드2200 (AA-) 팔자", False),
                          ({"issuers": "국민카드, 현대"}, "27.9.6(월) 국카414-2(사) 팔자", True), ({"issuers": "국민카드, 현대"}, "27.8.30 현카857-2 팔자", True),
                          ({"issuers": "국민카드, 현대"}, "28.3.20 신한카드2200 팔자", False), ({}, "28.3.20 신한은행 팔자", False)]:
        rr = {"enabled": True, "bonds": [], "corp_all": False, "corp_unrated": False, "corp_rules": [], "corp_rows": {"카드채": {"on": True, **row}}}
        it = {"kind": "회사채", "text": txt, "key": txt, "bonds": [], "corp": True, "attrs": corp_attrs(txt)}
        if bool(recipient_wants(rr, it)) != exp:
            bad += 1
            print("FAIL 구분표", row, txt, "기대", exp)

    # 옛날 글이 한꺼번에 나간 사고(2026-12-16): 같은 긴 목록을 두 번 올린 경우 / 이력 앞이 잘린 경우 / 시각이 지난 글 / 1:N 간격
    post = "27.1.8 가나캐피탈1 팔자\r\n" * 12
    h1 = "가 (10:00:00) : " + post + "나 (10:05:00) : 26-5 55+\r\n" * 900 + "가 (13:39:20) : " + post
    h2 = h1 + "다 (13:39:24) : 26-5 56+\r\n"
    keep, warn = h1[-MAX_KEEP_CHARS:], []
    got = [new_suffix(keep, h2, warn.append, len(h1)), new_suffix(keep, h2[500:], warn.append, len(h1)), new_suffix(h1[-300:], h2[500:], warn.append, len(h1)),
           new_suffix(keep, h1, warn.append, len(h1)), new_suffix(keep, "새로 열림", warn.append, len(h1)), len(warn)]
    new1 = "다 (13:39:24) : 26-5 56+\r\n"
    if got != [new1, new1, new1, "", "", 1]:
        bad += 1
        print("FAIL new_suffix", [x if isinstance(x, int) else len(x) for x in got])
    noon = datetime.datetime(2026, 12, 16, 13, 39, 24)
    got = [is_old_message(x, noon) for x in ("13:39:20", "13:37:30", "13:37:00", "10:00:00", "13:39:40")] \
        + [is_old_message("23:59:50", datetime.datetime(2026, 12, 17, 0, 0, 5))]
    if got != [False, False, True, True, False, False]:
        bad += 1
        print("FAIL 지난 글", got)
    g, keep_fn, clock = globals(), (find_chat_window_kind, time.time), [1000.0]
    st6, sent6, log6 = Settings(path=os.devnull), [], []
    st6.data["recipients"] = [{"name": n, "enabled": True, "bonds": ["26-5", "통당"], "corp_all": False, "corp_unrated": False, "corp_rules": [], "corp_rows": {}}
                              for n in ("1:N 대화", "나")]
    e6 = Engine(st6, log6.append, can_send=False)
    e6.enabled, e6.send = True, lambda n, t: sent6.append((round(clock[0] - 1000, 1), n, t))
    try:
        g["find_chat_window_kind"], time.time = (lambda t: (1, "1:N" if "1:N" in t else "1:1")), (lambda: clock[0])
        nowt = datetime.datetime.now().strftime("%H:%M:%S")
        e6.handle_lines(["가 (%s) : 26-5 56+" % nowt, "가 (%s) : 통당 64-" % nowt, "가 (%s) : 26-5 57-" % nowt], "전체", live=True)
        for _ in range(12):
            clock[0] += 0.3
            e6.flush_outbox()
        got = [(t, x) for t, n, x in sent6 if n != "나"]
        n_direct = [t for t, n, _ in sent6 if n == "나"]
        e6.outbox["1:N 대화"] = [(clock[0] - 30, "늦은 것")]
        e6.flush_outbox()
        e6.outbox["1:N 대화"] = [(clock[0], "끈 뒤")]
        e6.enabled = False
        e6.flush_outbox()
    finally:
        g["find_chat_window_kind"], time.time = keep_fn
    if [x for _, x in got] != ["26-5 56+", "통당 64-", "26-5 57-"] or min(b[0] - a[0] for a, b in zip(got, got[1:])) < 1.2 \
            or n_direct != [0.0] * 3 or len(sent6) != 6 or not any("늦은 것" in x for x in log6) or e6.outbox["1:N 대화"]:
        bad += 1
        print("FAIL 1:N 간격", sent6, log6, e6.outbox)

    # 2026-12-17: 이력을 읽는 순간 새 글이 붙으면 다음 사람 이름 첫 글자("최")가 앞 글에 붙어서 서명이 안 지워진 채 나갔음
    g, kept = globals(), {k: globals()[k] for k in ("user32", "find_chat_window", "find_history_control", "get_text_length", "_win32gui")}
    L1, L2 = "김가나 (%s) : 26-5 56+ (가나 매크로 2090-0000)\r\n" % nowt, "최다라 (%s) : 26-5 57- [다라 2090-0001]\r\n" % nowt

    class FakeEdit:  # 길이를 잰 직후(끼어들기) 새 글이 붙는 창
        text, late = "옛날 글\r\n", ""

        def SendMessageW(self, h, msg, size, ptr):
            if msg == _WM_GETTEXTLENGTH:
                n, self.text, self.late = len(self.text), self.text + self.late, ""
                return n
            ctypes.memmove(ptr, ctypes.create_unicode_buffer(self.text[:size - 1]), size * 2 if len(self.text) >= size else (len(self.text) + 1) * 2)
            return 0

    fake, st9, log9 = FakeEdit(), Settings(path=os.devnull), []
    st9.data.update(sources=[{"room": "방", "take": "전체"}], recipients=[dict({"enabled": True, "corp_all": False, "corp_unrated": False, "corp_rules": [], "corp_rows": {}}, name="가", bonds=["26-5"])])
    e9 = Engine(st9, lambda x: log9.append(x.split(" : ", 1)[-1]), can_send=False)
    try:
        g.update(user32=fake, find_chat_window=lambda t: 1, find_history_control=lambda h: 1, _win32gui=lambda: type("W", (), {"IsWindow": staticmethod(lambda h: True)}))
        if get_text(1) != fake.text:
            bad += 1
            print("FAIL get_text")
        e9.poll()
        del log9[:]
        fake.text += L1
        n0 = len(fake.text)
        fake.late = L2
        if get_text(1) != fake.text[:n0]:
            bad += 1
            print("FAIL get_text 딸려 온 글자")
        fake.text = fake.text[:n0] + "최"  # 쓰는 중인 글이 보여도
        e9.poll()
        fake.text = fake.text[:n0] + L2
        e9.poll()
    finally:
        g.update(kept)
    if log9 != ["26-5 56+", "26-5 57-"] or complete_lines("가\r\n나", {"tail": "나"}) != "가\r\n나":
        bad += 1
        print("FAIL 쓰는 중인 글", log9)
    held = []
    e9.hold = lambda n, t, why: held.append(why)
    e9.send("가", "27.12.12 (일) 가나허브 (민4.003) 팔자 (가나 매크로 2090-0000) 최")
    if len(held) != 1 or "전화번호" not in held[0] or SIG_LEFT_RE.search("28.6.27(화) 자산관리공사제69회5006-27(녹) 민 3.886% (끝.93, AAA) 팔자 언더3 100억"):
        bad += 1
        print("FAIL 전화번호 남은 글", held)

    # 중복 간격: 회사채 30초, 국고채 60초. 방이 달라도, 쓴 모양이 달라도 보내는 문구가 같으면 같은 것
    st7, log7, keep_time, clk = Settings(path=os.devnull), [], time.time, [1000.0]
    st7.data["recipients"] = [{"name": "가", "enabled": True, "bonds": ["26-5"], "corp_all": True, "corp_unrated": False, "corp_rules": [], "corp_rows": {}}]
    e7 = Engine(st7, log7.append, can_send=False)
    try:
        time.time = lambda: clk[0]
        for at, body, take in [(0, "28.1.15 가나은행 (민3.9 끝.5) 팔자", "전체"), (0, "26-5 55+", "전체"), (29, "28.1.15(토) 가나은행(민3.9, 끝전0.5) 팔자 (수반)", "회사채"),
                               (31, "28.1.15 가나은행 (민3.9 끝.5) 팔자", "회사채"), (31, "26-5 55+", "전체"), (61, "26-5 55+", "전체")]:
            clk[0] = 1000.0 + at
            e7.handle_lines(["나 (09:00:00) : " + body], take)
            log7.append(at)
    finally:
        time.time = keep_time
    got = [x if isinstance(x, int) else x.split(" : ", 1)[1] for x in log7]
    quote = "28.1.15(토) 가나은행 민 3.9% (끝.5) 팔자"
    if got != [quote, 0, "26-5 55+", 0, 29, quote, 31, 31, "26-5 55+", 61]:
        bad += 1
        print("FAIL 중복 간격", got)

    # 만기 지정 조건(2026-12-16): 같은 호가는 30분에 한 번, 바뀌면 바로. 만기 없는 사람은 전처럼 30초
    for a, b, same in [("28.1.15(토) 가나은행 민 3.9% (끝.5) 팔자 +1원", "28.1.15(토) 가나은행 민 3.90% (AAA) 팔자 +1원 3.885% 100억", True),
                       ("28.1.15(토) 가나은행 민 3.9% 팔자", "28.1.15(토) 가나은행 민 3.91% 팔자", False),  # 회차가 없고 민평이 다르면 다른 종목
                       ("28.1.15(토) 가나카드12-1 민 3.9% (AA+) 팔자", "28.1.15(토) 가나카드12-1 팔자 50억", True),
                       ("28.1.15(토) 가나카드12-1 팔자", "28.1.15(토) 가나카드12-2 팔자", False), ("28.1.15(토) 가나카드12-1 팔자", "28.1.15(토) 가나카드12-1 사자", False),
                       ("28.1.15(토) 가나카드12-1 팔자 -4", "28.1.15(토) 가나카드12-1 팔자 -5", False), ("28.1.15(토) 가나카드12-1 팔자 언더2", "28.1.15(토) 가나카드12-1 팔자 언더2.5", False),
                       ("28.1.15(토) 가나카드12-1 팔자 3.90%", "28.1.15(토) 가나카드12-1 팔자 3.9%", True), ("28.1.15(토) 가나카드12-1 팔자 +10원", "28.1.15(토) 가나카드12-1 팔자 +1원", False),
                       ("28.1.15(토) 가나카드12-1 팔자 언더10", "28.1.15(토) 가나카드12-1 팔자 언더1", False), ("28.1.15(토) 가나카드12-1 팔자 / 사자 민평", "28.1.15(토) 가나카드12-1 팔자", False)]:
        if (quote_identity(a) == quote_identity(b)) != same:
            bad += 1
            print("FAIL 같은 호가", a, b, quote_identity(a), quote_identity(b))
    base = {"enabled": True, "bonds": [], "corp_all": False, "corp_unrated": False, "corp_rules": [], "corp_rows": {}}
    rows8 = lambda **k: {"은행채": {"on": True, **k}}  # noqa: E731
    Q = "28.1.15 가나은행 (민3.9 끝.5) 팔자 "
    feed = [(0, "나", ""), (40, "다", ""), (600, "다", "+1원"), (660, "나", ""), (700, "다", "+1원 3.885%"), (720, "다", ""), (900, "나", "100억"), (2600, "나", ""),
            (2640, "나", "")]  # 660: 나는 계속 같은 호가, 720: 다가 +1원에서 되돌림, 2600: 30분 지남
    time_keep = time.time
    for who, exp in [(dict(base, corp_rows=rows8(to="28.6")), [0, 600, 720, 2600]), (dict(base, corp_rules=[parse_rule("28년 1월 가나은행")]), [0, 600, 720, 2600]),
                     (dict(base, corp_rows=rows8(to="28.6"), corp_repeat_min=60), [0, 600, 720]),
                     (dict(base, corp_rows=rows8(to="28.6"), corp_repeat_min=0), [x[0] for x in feed]), (dict(base, corp_rows=rows8()), [x[0] for x in feed]),
                     (dict(base, corp_rows=rows8(to="28.6"), corp_all=True), [x[0] for x in feed])]:
        st8, log8 = Settings(path=os.devnull), []
        st8.data["recipients"] = [dict(who, name="가")]
        e8, got = Engine(st8, log8.append, can_send=False), []
        try:
            for at, sender, tail in feed:
                time.time = lambda v=5000.0 + at: v
                n = len(log8)
                e8.handle_lines(["%s (09:00:00) : %s%s" % (sender, Q, tail)], "전체")
                got += [at] * (len(log8) - n)
        finally:
            time.time = time_keep
        if got != exp:
            bad += 1
            print("FAIL 만기 지정 반복", {k: v for k, v in who.items() if v}, got, exp)
    st8.data["recipients"] = [dict(base, name="가", corp_rows=rows8(to="28.6"))]  # OFF 때 본 것, 보류된 것은 보낸 것으로 치지 않음
    e8, got = Engine(st8, lambda x: None, can_send=False), []
    e8.submit = lambda name, text: (got.append(text), e8.hold(name, text, "창이 닫힘") if len(got) == 1 else None)
    e8.handle_lines(["나 (09:00:00) : " + Q], "전체")
    e8.enabled = True
    for _ in range(4):
        e8.handle_lines(["나 (09:00:00) : " + Q], "전체")
    if len(got) != 2:
        bad += 1
        print("FAIL 만기 지정 보류", got)

    # 두 방 같이 보기(2026-12-16): 블커본드의 회사채도 읽고, 두 방에 같이 올라온 호가는 한 번만
    logs = []
    two = Settings(path=os.devnull)
    two.data["recipients"] = [{"name": "가", "enabled": True, "bonds": ["26-5"], "corp_all": False, "corp_unrated": False, "corp_rules": [],
                               "corp_rows": {"은행채": {"on": True}}}]
    e2 = Engine(two, logs.append, can_send=False)
    takes = [x["take"] for x in two.sources]
    e2.handle_lines(["딜러1 (09:00:01) : 28.1.15(금) 하나은행 (민3.9, 끝.5) 팔자", "딜러2 (09:00:01) : 26-5 555 팔자"], takes[0])
    e2.handle_lines(["딜러1 (09:00:03) : 28.1.15(금) 하나은행(민3.9, 끝.5) 팔자 (", "딜러2 (09:00:04) : 26-5 555 팔자"], takes[1])
    e2.handle_lines(["딜러1 (09:00:09) : 28.1.15(금) 하나은행 (민3.9, 끝.5) +1원 팔자"], takes[1])
    got = [x.split(" : ", 1)[1] for x in logs]
    if got != ["28.1.15(금) 하나은행 (민3.9, 끝.5) 팔자", "26-5 555-", "28.1.15(금) 하나은행 (민3.9, 끝.5) +1원 팔자"]:
        bad += 1
        print("FAIL 두 방", takes, logs)
    if classify("18-10/25-10사자 다량 가능") or strip_signature("28.1.15 가나카드1 팔자 (민평: 4.0%, AA+) (가나증권 T.0000-0000)") \
            != "28.1.15 가나카드1 팔자 (민평: 4.0%, AA+)":
        bad += 1
        print("FAIL 국고 나열/서명")

    # 회사채 양식(2026-12-16 사용자 확정: 날짜(요일) 종목명 민평 (끝전, 등급) 방향 호가 / 코드는 괄호 / 회차 유지 / 수수료 표시 뺌)
    for txt, exp in [
            ("28.7.24 가나캐587-1 (민4.806 .62 월 AA-) 팔자", "28.7.24(월) 가나캐피탈587-1 민 4.806% (끝.62, AA-) 팔자"),
            ("가나캐피탈587-1(28.7.24,평일) +5원 3.983% 팔자 (민 4.029%,끝전.6)", "28.7.24(월) 가나캐피탈587-1 민 4.029% (끝.6) 팔자 +5원 3.983%"),
            ("27.12.8 가나은행~EC8 (민3.8, 끝전 92)..+1원팔자 (수반)", "27.12.8(수) 가나은행(~EC8) 민 3.8% (끝.92) 팔자 +1원"),
            ("27.12.8(수) 산금E88 민3.826(끝.63) 팔자 100 수수10", "27.12.8(수) 산금(~E88) 민 3.826% (끝.63) 팔자 100억"),
            ("28.6.27 가나공사제69회5006-27(녹) (민 3.886 끝.93 AAA) 언더5 팔자 동통", "28.6.27(화) 가나공사제69회5006-27(녹) 민 3.886% (끝.93, AAA) 팔자 언더5 동통"),
            ("28.5.12 KB국카282 (민4.076...53 a0) 매수 -3bp 50억", "28.5.12(금) 케이비국민카드282 민 4.076% (끝.53, A0) 사자 언더3 50억"),
            ("28.12.8 가나은행 (민3.928 .0 평일) -4 팔자", "28.12.8(금) 가나은행 민 3.928% (끝.0) 팔자 -4"),
            ("27.9.6 국카414-2(사) +3원 3.956 팔자", "27.9.6(월) 케이비국민카드414-2(사) 팔자 +3원 3.956%"),
            ("27.9.6 가나카드414(3.956) +3원 팔자", "27.9.6 가나카드414(3.956) +3원 팔자"),
            # 아래는 원문 그대로(수수료 표시만 뺌)
            ("27.1.26(수) 가나카드1 (민3.9) 팔자", "27.1.26(수) 가나카드1 (민3.9) 팔자"),  # 요일이 틀림(화)
            ("28.7.24 가나카드1 (민3.9) -1.5원 3.764/-2.5원 사자 3.822% (수10)", "28.7.24 가나카드1 (민3.9) -1.5원 3.764/-2.5원 사자 3.822%"),
            ("28.7.24 가나카드1 (민3.9) 팔자 5월물 관심", "28.7.24 가나카드1 (민3.9) 팔자 5월물 관심"),
            ("28.7.24 가나은행 (민3.9) 팔자 (3년 테이블 3.901)", "28.7.24 가나은행 (민3.9) 팔자 (3년 테이블 3.901)"),
            # 공사·특은·은행·지주에서 자주 안 맞던 글(2026-12-16 사용자)
            ("27.1.25 가나전력(3.679 끝전 0.61) 팔자 수반", "27.1.25(월) 가나전력 민 3.679% (끝.61) 팔자"),
            ("가나금융지주 (31.10.23 평일 민3.943 끝4원) 팔자", "31.10.23(목) 가나금융지주 민 3.943% (끝.4) 팔자"),
            ("27.2.5 중금(변) 팔자 (민3.796, 끝.52, KOFR+34bp)", "27.2.5(금) 중금(변) 민 3.796% (끝.52, KOFR+34bp) 팔자"),
            ("27.1.15 중금채(이표,GF14) 민3.602,끝전0.49 팔자 100억", "27.1.15(금) 중금채(~GF14) 민 3.602% (끝.49) 팔자 100억 이표"),
            ("32.7.11 가나철도 (민3.913 7 일) 언더2 팔자", "32.7.11(일) 가나철도 민 3.913% (끝.7) 팔자 언더2"),
            ("28.5.27(토) 가나전력846 팔자 (민 3975)", "28.5.27(토) 가나전력846 민 3.975% 팔자"),
            ("27.2.12 산금 (민3.654, 끝.28) -1원팔자 3.734% (수반) /-2.5원사자 3.828%", "27.2.12(금) 산금 민 3.654% (끝.28) 팔자 -1원 3.734% / 사자 -2.5원 3.828%"),
            ("29.5.9 가나금융지주62-2 (민3.990 끝0.91 수 AAA) 팔고 2년내외 회사채 사자", "29.5.9(수) 가나금융지주62-2 민 3.990% (끝.91, AAA) 팔고 2년내외 회사채 사자"),
            ("29.11.9(금) 가나발전82-2 (민4.047% AAA) / 유사만기 발전채 교체", "29.11.9(금) 가나발전82-2 민 4.047% (AAA) / 유사만기 발전채 교체"),
            ("28.2.10(목) 가나카드2 (민4.023 끝.23) 언더 2 팔자 (교체가능)", "28.2.10(목) 가나카드2 민 4.023% (끝.23) 팔자 언더2 (교체가능)")]:
        if tidy_corp(txt) != exp:
            bad += 1
            print("FAIL 회사채 양식", txt, "|", tidy_corp(txt), "|", _format_corp(txt)[1])

    # 등급 채우기(2026-12-16 사용자: 공사·특은·은행채 말고는 인포맥스 등급을 넣음)
    global RATINGS
    keep, RATINGS = RATINGS, rt
    for txt, exp in [
            ("28.4.18(화) 가나캐피탈228-3 (민4.5 끝.7) 팔자", "28.4.18(화) 가나캐피탈228-3 민 4.5% (끝.7, A+) 팔자"),
            ("28.5.30 마바증권2501-1 (민4.5) 팔자", "28.5.30(화) 마바증권2501-1 민 4.5% (AA0) 팔자"),
            ("28.4.18(화) 가나캐피탈228-3 (민4.5 끝.7 A-) 팔자", "28.4.18(화) 가나캐피탈228-3 민 4.5% (끝.7, A-) 팔자"),  # 적힌 등급이 먼저
            ("27.3.9(화) 산금E88 (민3.9) 팔자", "27.3.9(화) 산금(~E88) 민 3.9% 팔자"),  # 특은채: 안 넣음
            ("27.9.9 처음보는회사1 (민3.9) 팔자", "27.9.9(목) 처음보는회사1 민 3.9% 팔자"),  # 모르면 안 넣음
            ("28.4.18(화) 가나캐피탈228-3 (민4.5) +2원 팔자 / +1원 사자", "28.4.18(화) 가나캐피탈228-3 민 4.5% (A+) 팔자 +2원 / 사자 +1원"),
            ("28.4.18(수) 가나캐피탈228-3 (민4.5) 팔자", "28.4.18(화) 가나캐피탈228-3 민 4.5% (A+) 팔자"),  # 그 날 만기인 종목이 있으면 요일만 고침
            ("28.4.18(수) 가나캐피탈999-3 (민4.5) 팔자", "28.4.18(수) 가나캐피탈999-3 (민4.5) 팔자")]:
        if tidy_corp(txt) != exp:
            bad += 1
            print("FAIL 등급 채우기", txt, "|", tidy_corp(txt))
    RATINGS = keep
    for on, exp in [(True, ["28.7.24(월) 가나캐피탈587-1 민 4.806% 팔자"]),  # 두 사람이 다르게 쓴 같은 호가 -> 한 번
                    (False, ["28.7.24 가나캐587-1 (민4.806) 팔자", "가나캐피탈587-1(28.7.24) 민4.806 팔자"])]:
        logs = []
        st4 = Settings(path=os.devnull)
        st4.data.update(corp_format=on, recipients=[{"name": "가", "enabled": True, "bonds": [], "corp_all": False, "corp_unrated": False,
                                                     "corp_rules": [], "corp_rows": {"캐피탈채": {"on": True}}}])
        Engine(st4, logs.append, can_send=False).handle_lines(
            ["딜러1 (09:00:01) : 28.7.24 가나캐587-1 (민4.806) 팔자", "딜러2 (09:00:02) : 가나캐피탈587-1(28.7.24) 민4.806 팔자"], "회사채")
        if [x.split(" : ", 1)[1] for x in logs] != exp:
            bad += 1
            print("FAIL 양식 전달", on, logs)

    # 한 글에 여러 종목 -> 종목별로 나눠 조건을 따로 봄
    logs = []
    st5 = Settings(path=os.devnull)
    st5.data.update(recipients=[{"name": "가", "enabled": True, "bonds": [], "corp_all": False, "corp_unrated": False, "corp_rules": [], "corp_rows": {"특은채": {"on": True}}}])
    Engine(st5, logs.append, can_send=False).handle_lines(["딜러1 (09:00:01) : 27.3.24 산금(FRN) 팔자 (민 3.59 끝.00) 27.10.21 가나카드1 팔자 (민 3.836)"], "회사채")
    if [x.split(" : ", 1)[1] for x in logs] != ["27.3.24(수) 산금(FRN) 민 3.59% (끝.00) 팔자"]:
        bad += 1
        print("FAIL 여러 종목 나누기", logs)

    # 1분 한도는 받는 사람별(2026-12-16): 넘은 사람만 멈추고, 다른 사람은 계속, 풀면 다시 나감
    e3 = Engine(Settings(path=os.devnull), lambda m: None, can_send=False)
    e3.enabled = True
    e3._sent_times = {"가": [time.time()] * MAX_SENDS_PER_MIN, "나": [time.time()] * (MAX_SENDS_PER_MIN - 1), "다": [time.time() - 61] * 200}
    got = [e3._rate_ok("가"), e3._rate_ok("나"), e3._rate_ok("다"), sorted(e3.paused), e3.enabled]
    e3.send("가", "26-5 61-")  # 멈춘 사람에게는 보류
    got += [e3.stats["held"]]
    e3.resume("가")
    got += [e3._rate_ok("가"), sorted(e3.paused)]
    if got != [False, True, True, ["가"], True, 1, True, []]:
        bad += 1
        print("FAIL 1분 한도", got)

    # 제외(2026-12-16 사용자: "은행채인데 신한은행은 제외, 공사채인데 발전자회사는 제외")
    for name, ex, yes, no in [
            ("은행채", "신한은행", ["28.1.15 하나은행 팔자", "28.1.15 국민은행(~e1) 팔자"], ["28.1.15 신한은행 팔자", "28.1.15 신한채 팔자", "28.1.15 신은 팔자", "신한은행(28.1.15) 팔자"]),
            ("은행채", "신한, 하나채", ["28.1.15 우리은행 팔자"], ["28.1.15 신은 팔자", "28.1.15 하나은행 팔자", "28.1.15 하은 팔자"]),
            ("공사채 전체", "발전자회사", ["28.1.15 한전900 팔자", "28.1.15 도로공사 팔자"], ["28.1.15 한수원60 팔자", "28.1.15 서부발83 팔자", "28.1.15 한국남동발전 팔자"]),
            ("공사채 전체", "RW 제로, 한국전력", ["28.1.15 도로공사 팔자"], ["28.1.15 LH400 팔자", "28.1.15 한전900 팔자", "28.1.15 캠코 팔자"]),
            ("공사채 전체", "LH", ["28.1.15 SH공사 팔자"], ["28.1.15 토지주택470 팔자", "28.1.15 토주공 팔자"]),
            ("특은채", "산업은행", ["28.1.15 중금채 팔자"], ["28.1.15 산금채(~E8) 팔자", "28.1.15 산금E88 팔자", "28.1.15 산업금융채권 팔자"]),
            ("여전채 전체", "카드, 메리츠캐피탈", ["28.1.15 하나캐400 팔자"], ["28.1.15 국카400 팔자", "28.1.15 메리츠캐 팔자"]),
            ("캐피탈채", "지주보증", ["28.1.15 한투캐100 팔자"], ["28.1.15 한투캐100(지주보증) 팔자"]),
            ("은행채", "은행", [], ["28.1.15 하나은행 팔자"]), ("RW 제로", "공사채", [], ["28.1.15 캠코 팔자"])]:
        rr = {"enabled": True, "bonds": [], "corp_all": False, "corp_unrated": False, "corp_rules": [],
              "corp_rows": {name: {"on": True, "exclude": ex}}}
        for txt, exp in [(x, True) for x in yes] + [(x, False) for x in no]:
            it = {"kind": "회사채", "text": txt, "key": txt, "bonds": [], "corp": True, "attrs": corp_attrs(txt)}
            if bool(recipient_wants(rr, it)) != exp:
                bad += 1
                print("FAIL 제외", name, ex, txt, "기대", exp)
    for rtxt, exp in [("은행채 신한은행 제외", (["은행채"], [], "신한은행")), ("공사채 (발전 자회사 제외)", (["공사채 전체"], [], "발전 자회사")),
                      ("28년 공사채 RW 제로, 발전자회사는 빼고 AA+ 이상", (["공사채 전체"], [], "RW 제로, 발전자회사")),
                      ("롯데 롯데캐피탈 제외", ([], ["롯데"], "롯데캐피탈")), ("신한은행 제외", None), ("카드, 캐피탈 제외", None),
                      ("제외 신한은행", None), ("은행채 은행 제외", None)]:
        pr = parse_rule(rtxt)
        if (pr and (pr["sectors"], pr["issuers"], pr["exclude"])) != exp:
            bad += 1
            print("FAIL 제외 조건", rtxt, pr)

    # 서명 제거(2026-12-15: 회사채 뒤에 회사 이름이 남아 나간 건). 회사·번호는 가짜
    q = "28.1.22(토) 가나금융30-3 (AAA) 민3.984(끝.56원)..팔자"
    for inp, exp in [(q + " [가나증권 FI솔루션 (02-0000-0000)]", q),             # 괄호 겹침
                     (q + " / [가나증권 FI솔루션 (02-0000-0000)]", q),
                     (q + "  (가나 채권금융팀 0000-0000) [가나 채권금융부 0000-0000]", q),  # 서명 두 개
                     (q + " (가나 금융투자솔루션 000-000)", q),
                     (q + " (가나 6211.8241)", q),
                     (q + " [가나 2184-2646/7]", q),
                     (q + " <가나증권 0000-0000>", q),
                     (q + " [가나증권]", q),
                     ("27.6.11(금) 가나캐피탈538-4 팔자 (민 4.029, 끝전.13)",) * 2,    # 서명 없음 -> 호가 정보 유지
                     ("27.1.12 가나캐417-7 팔자(수10)",) * 2,
                     ("12/16 가나제삼차 3.60% 매도 (나다증권 사모사채 인수확약 / 본PF) (가나 02-0000-0000)",
                      "12/16 가나제삼차 3.60% 매도 (나다증권 사모사채 인수확약 / 본PF)"),
                     ("27.6.11 가나캐 팔자 (민 4.029 끝.13) [가나 0000-0000]", "27.6.11 가나캐 팔자 (민 4.029 끝.13)")]:
        got = strip_signature(inp)
        if got != exp:
            bad += 1
            print("FAIL strip_signature", repr(inp), repr(got))

    # 전송 뒤 커서 되돌리기(2026-12-15): 창 10=1:N, 20=사용자가 치던 창(칸 21), 30=다른 창, 40=방
    for label, home, others, steps, want_place, want_n in [
            ("케이본드가 가져감 -> 되돌림", (20, 21), [], [((20, 21), None), ((10, 11), None)], (20, 21), 1),
            ("두 번 가져감 -> 두 번 다", (20, 21), [], [((10, 11), None), ((10, 11), None)], (20, 21), 2),
            ("사용자가 1:N을 직접 누름 -> 그대로", (20, 21), [], [((20, 21), 10), ((10, 11), None)], (10, 11), 0),
            ("Alt+Tab -> 그대로", (20, 21), [], [((20, 21), "any"), ((10, 11), None)], (10, 11), 0),
            ("작업표시줄에서 고름 -> 그대로", (20, 21), [], [((99, None), 99), ((10, 11), None)], (10, 11), 0),
            ("다른 창으로 옮긴 뒤 가져감 -> 옮긴 자리로", (20, 21), [], [((30, 31), 30), ((10, 11), None)], (30, 31), 1),
            ("원래 1:N에 있었음 -> 그대로", (10, 11), [], [((10, 11), None)], (10, 11), 0),
            ("치던 방에도 보냄, 1:N이 가져감 -> 방으로", (40, 41), [40], [((40, 41), None), ((10, 11), None)], (40, 41), 1)]:
        now_at, calls = {"p": home, "sw": None}, []
        saved = {k: g[k] for k in ("get_user_place", "user_switch_target", "restore_place", "root_of", "is_shell_window")}
        try:
            g["get_user_place"] = lambda: now_at["p"]
            g["user_switch_target"] = lambda: now_at["sw"]
            g["restore_place"] = lambda p: (calls.append(p), now_at.__setitem__("p", p)) and True
            g["root_of"] = lambda h: h
            g["is_shell_window"] = lambda h: h == 99
            fgd = FocusGuard()
            for t in [10] + others:
                fgd.watch(t, fgd.capture(), start_thread=False)
            for now_at["p"], now_at["sw"] in steps:
                fgd.step()
            captured = fgd.capture()
            fgd._targets = {10: 0}
            done = not fgd.step()
        finally:
            g.update(saved)
        if now_at["p"] != want_place or len(calls) != want_n or not done or captured != want_place:
            bad += 1
            print("FAIL focus guard", label, now_at, calls, done, captured)

    # 종목 입력칸(2026-12-15)
    uni = ["통당", "구통", "27.7.2통", "28.3.3통", "26-5", "25-10", "24-13"]
    for inp, exp in [("26-5", (["26-5"], [])),
                     ("26-05, 25-10  통당", (["26-5", "25-10", "통당"], [])),
                     ("27.7.2 통안 28.3.3 27.7.2통", (["27.7.2통", "28.3.3통"], [])),
                     ("99-1 26-5", (["26-5"], ["99-1"])),
                     ("", ([], []))]:
        got = resolve_bond_tokens(inp, uni)
        if got != exp:
            bad += 1
            print("FAIL resolve_bond_tokens", repr(inp), got, exp)

    # 1:N 허용(2026-12-15): 같은 이름 창 2개면 보류 / 첫 백그라운드 확인 실패 시 그 건은 키 입력으로 다시 안 보냄
    for n_windows, bg_works in [(2, True), (1, False)]:
        eng3 = Engine(Settings(path=os.devnull), lambda m: None, can_send=False)
        eng3._compose_for = lambda name: 1
        typed3, box3 = [], {"t": ""}
        eng3._send_typing = lambda *a: typed3.append(a)
        saved = {k: g[k] for k in ("set_text", "get_text", "get_text_length", "post_enter",
                                   "find_chat_window_kind", "count_chat_windows")}
        try:
            g["find_chat_window_kind"] = lambda t: (1, "1:N")
            g["count_chat_windows"] = lambda t, n=n_windows: n
            g["get_text"] = lambda h: box3["t"]
            g["get_text_length"] = lambda h: len(box3["t"])
            g["set_text"] = lambda h, t: box3.__setitem__("t", t)
            g["post_enter"] = (lambda h: box3.__setitem__("t", "")) if bg_works else (lambda h: None)
            eng3.send("1:N 대화", "26-5 61-")
        finally:
            g.update(saved)
        ok = (eng3.stats["held"] == 1 and not typed3 and box3["t"] == ""
              and (n_windows == 2 or eng3._bg_mode.get("1:N 대화") is False))
        if not ok:
            bad += 1
            print("FAIL 1:N guard", n_windows, bg_works, eng3.stats, typed3, box3, eng3._bg_mode)
    print("selftest: classify %d + rules %d + grouping + corp_attrs + routing + wait_for_text + 통안 + 백그라운드전송 + 종목입력 + 1:N + 서명제거 + 커서되돌리기 + 채권구분 + 인포맥스등급 + 구분표 + 제외 + 두 방 + 1분한도 + 회사채양식 + 등급채우기, failures: %d"
          % (len(SELFTEST_CASES), len(RULE_CASES), bad))
    return bad == 0


def run_replay(n_lines):
    def log(msg):
        line = "[%s] %s" % (ts(), msg)
        print(line, flush=True)
        write_log_file(line)

    settings = Settings()
    settings.load(log)
    eng = Engine(settings, log, can_send=False)
    for src in settings.sources:
        h = find_chat_window(src["room"])
        if not h:
            log("'%s' 창이 열려 있지 않음" % src["room"])
            continue
        lines = get_text(find_history_control(h)).split("\r\n")[-n_lines:]
        log("[replay] %s(%s) 최근 %d줄 (전송 안 함)" % (src["room"], src["take"], len(lines)))
        eng.handle_lines(lines, src["take"], replay=True)
    log("[replay 결과] 인식 %(detected)d건 / 받을 사람 없음 %(noone)d건" % eng.stats)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--replay", type=int, metavar="N")
    ap.add_argument("--no-elevate", action="store_true")
    ap.add_argument("--gui-smoke", type=float, metavar="S")
    args = ap.parse_args()

    if args.selftest:
        sys.exit(0 if run_selftest() else 1)
    if args.replay:
        run_replay(args.replay)
        return
    if not is_admin() and not args.no_elevate:
        if relaunch_as_admin(sys.argv[1:]):
            return
        message_box("관리자 권한으로 실행하지 못했습니다(취소됨).\n이대로 열면 감지·로그만 되고 전송은 안 됩니다.")
    if not ensure_single_instance():
        message_box("호가 전달기가 이미 실행 중입니다.\n중복 전송을 막기 위해 새로 띄우지 않습니다.")
        return
    try:
        from pywinauto.timings import Timings
        Timings.fast()
    except ImportError:
        message_box("pywinauto가 설치되어 있지 않습니다.\n명령창에서: python -m pip install pywinauto pywin32")
        return
    run_gui(smoke_seconds=args.gui_smoke)


if __name__ == "__main__":
    main()
