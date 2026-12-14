# -*- coding: utf-8 -*-
"""
케이본드 1:N 호가 전달기 — v0.1 (wip: 실제 1:N 전송 경로는 아직 미검증)

'[채권] 블커본드' 방에 올라오는 호가를 실시간으로 읽어서, forward_bonds.txt에 적힌
종목만 골라 "정리된 형태"로 '1:N 대화' 창에 보냄. 받는 사람은 1:N 창에 사용자가 직접
체크해둔 사람들이며, 이 프로그램은 수신자 체크 상태를 절대 건드리지 않음.

사용법 (관리자 권한 PowerShell — 케이본드가 관리자 권한으로 떠 있어서 필요):
    python kbond_forwarder.py                 # 제어창(ON/OFF 버튼) 실행. 시작은 항상 OFF.
    python kbond_forwarder.py --replay 300    # 블커본드 최근 300줄로 "보냈을 문구"만 출력(전송 안 함)
    python kbond_forwarder.py --dry-seconds 60  # 60초간 실시간 감지만(전송 안 함)

전송 ON/OFF (2026-12-14 사용자 요청):
- OFF(기본값): 감지·로그만 함. "[OFF·전송안함] 보냈을 문구: ..." 로 무엇이 나갈지 미리 확인.
- ON: 실제로 1:N 창에 입력하고 Enter. ON으로 바꿀 때 관리자 권한 / 전달 종목 목록 /
  1:N 창 입력창을 확인하고, 하나라도 안 되면 ON을 거부함.

정리된 형태 (사용자 선택: 원문 그대로가 아니라 정리해서):
    "26-8 625- 20억"  =  {종목} {호가}{방향 +/-} {수량}억   (수량 없으면 생략)
  원래 보낸 딜러의 이름·회사·전화번호(서명)는 빠짐. 사자/팔자는 +/-로 통일.

안전장치:
- 중복 실행 차단: 같은 프로그램이 이미 떠 있으면 시작 안 함 (2026-12-14 watcher에서 구버전이
  안 꺼진 채 신버전이 또 떠서 같은 메시지에 두 번 반응한 사고가 실제로 있었음).
- ㅎㅈ(확정)이 들어간 메시지는 호가가 아니라 체결 확인이라 전달 안 함.
- 같은 종목·호가·방향은 DEDUP_SEC(60초) 안에 다시 안 보냄 — 블커본드에서 여러 딜러가 같은
  호가를 연달아 올려도 1:N 상대방들에게 도배되지 않게.
- 1:N 입력창에 사용자가 쓰던 글이 있으면 전송 보류(남의 초안에 덧붙여 보내는 사고 방지).
- 입력 후 Enter 전에 입력창 내용을 다시 읽어서 의도한 문구와 정확히 같을 때만 Enter.
  다르면 지우고 전송 취소.
- 화면이 잠겨 있으면 Windows가 입력 시뮬레이션을 막아서 전송이 실패함 — 보류로 기록하고
  잠금 해제 후 들어오는 호가부터 다시 보냄(2026-09-04 사용자 결정: 잠금 해제 후에만 동작).

알려진 한계:
- 1:N 창에서 Enter가 실제로 전송인지(줄바꿈이 아닌지)는 아직 실측 안 함. 전송 후 입력창이
  비지 않으면 로그에 경고를 남기니, 첫 ON 테스트는 1:N에 본인/테스트 상대만 체크해서 할 것.
- 파싱 규칙은 kbond_common.MSG_QUOTE_RE — "625/63셋", "+2원팔자" 같은 변형은 아직 못 잡음
  (놓치는 쪽이 잘못 보내는 쪽보다 안전).
- 전송하는 순간에는 키보드 포커스를 1:N 창으로 가져감 — 다른 창에서 타이핑 중이면 방해될 수 있음.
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
    CHAT_LINE_RE,
    ensure_single_instance,
    find_compose_box,
    find_history_box,
    find_room_window,
    get_focused_hwnd,
    get_new_suffix,
    get_text_fast,
    get_text_length_fast,
    is_admin,
    parse_quote_full,
    strip_signature,
)

SOURCE_ROOM_TITLE = "[채권] 블커본드"
TARGET_WINDOW_TITLE = "1:N 대화"
TARGET_COMPOSE_CLASS = "TRichEdit"   # 1:N 창(TfrmMultiChat)의 입력창 클래스 — 2026-12-14 실측
BONDS_FILE = os.path.join(HERE, "forward_bonds.txt")
LOG_PATH = os.path.join(HERE, "kbond_forwarder.log")

POLL_MS = 300
DEDUP_SEC = 60
MAX_KEEP_CHARS = 20000
CONFIRM_MARK = "ㅎㅈ"
REATTACH_EVERY_SEC = 5

# pywinauto type_keys에서 특수 의미를 갖는 문자(+는 Shift 등) — 그대로 보내면 "625+"가 깨짐
_TYPE_KEYS_SPECIAL = re.compile(r"([+^%~(){}\[\]])")


def ts():
    return datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]


def write_log_file(line):
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def format_forward(p):
    text = "%s %s%s" % (p["bond"], p["quote"], p["sign"])
    if p["qty"]:
        text += " %s억" % p["qty"]
    return text


def escape_for_type_keys(text):
    return _TYPE_KEYS_SPECIAL.sub(r"{\1}", text)


class BondList:
    """forward_bonds.txt — 실행 중에 고쳐도 다음 폴링에서 자동으로 다시 읽음."""

    def __init__(self, path):
        self.path = path
        self.mtime = None
        self.bonds = set()

    def refresh(self):
        try:
            m = os.path.getmtime(self.path)
        except OSError:
            changed = self.mtime is not None or self.bonds
            self.mtime, self.bonds = None, set()
            return bool(changed)
        if m == self.mtime:
            return False
        self.mtime = m
        bonds = set()
        with open(self.path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.split("#", 1)[0].strip()
                if line:
                    bonds.add(line)
        self.bonds = bonds
        return True


class Forwarder:
    def __init__(self, log, can_send=True):
        self.log = log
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

    # ── 창 연결 ────────────────────────────────────────────────
    def attach_source(self):
        h = find_history_box(find_room_window(SOURCE_ROOM_TITLE)).handle
        self.src_hwnd = h
        self.prev_text = get_text_fast(h)
        self.prev_len = len(self.prev_text)
        self.log("감시 시작: %s (기존 이력 %d자는 무시, 이후 새 메시지만 처리)" % (
            SOURCE_ROOM_TITLE, self.prev_len))

    def attach_target(self):
        self.target_box = find_compose_box(
            find_room_window(TARGET_WINDOW_TITLE), class_name=TARGET_COMPOSE_CLASS)
        return self.target_box

    # ── ON/OFF ─────────────────────────────────────────────────
    def set_enabled(self, on):
        if on:
            reason = None
            if not self.can_send:
                reason = "이 실행 모드에서는 전송할 수 없음"
            elif not is_admin():
                reason = "관리자 권한이 아님(케이본드가 관리자 권한이라 입력이 막힘) — PowerShell을 관리자 권한으로 다시 실행"
            elif not self.bonds.bonds:
                reason = "전달할 종목이 없음 — forward_bonds.txt에 종목을 적어주세요"
            else:
                try:
                    self.attach_target()
                except Exception as e:
                    reason = "'1:N 대화' 창/입력창을 못 찾음 (%s) — 1:N 창을 열어두세요" % e
            if reason:
                self.log("[ON 거부] " + reason)
                return False
        self.enabled = on
        self.log("전송 ON — 지금부터 1:N 창에 실제로 보냅니다" if on
                 else "전송 OFF — 감지·로그만 합니다(전송 안 함)")
        return True

    # ── 감지 ───────────────────────────────────────────────────
    def poll(self):
        if self.bonds.refresh():
            self.log("전달 종목 목록: %s" % (", ".join(sorted(self.bonds.bonds)) or "(비어있음)"))

        if self.src_hwnd is None or not win32gui.IsWindow(self.src_hwnd):
            now = time.time()
            if now - self._last_attach_try < REATTACH_EVERY_SEC:
                return
            self._last_attach_try = now
            try:
                self.attach_source()
                self._last_attach_err = None
            except Exception as e:
                msg = str(e)
                if msg != self._last_attach_err:
                    self.log("[대기] 블커본드 창을 못 찾음 — 창을 열어두면 자동으로 연결합니다 (%s)" % msg)
                    self._last_attach_err = msg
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
        for raw in lines:
            raw = raw.strip()
            if not raw:
                continue
            m = CHAT_LINE_RE.match(raw)
            if not m:
                continue
            msg = strip_signature(m.group("msg"))
            if CONFIRM_MARK in msg:
                continue  # 체결 확인 — 호가 아님
            p = parse_quote_full(msg)
            if not p:
                continue
            self.stats["detected"] += 1
            text = format_forward(p)

            if p["bond"] not in self.bonds.bonds:
                self.stats["offlist"] += 1
                if replay:
                    self.log("[목록외] %-18s <= %s" % (text, raw))
                continue

            key = (p["bond"], p["quote"], p["sign"])
            now = time.time()
            if not replay:
                last = self.recent.get(key)
                if last is not None and now - last < DEDUP_SEC:
                    self.log("[중복 생략] %s (%d초 안에 이미 처리)" % (text, DEDUP_SEC))
                    continue
                self.recent[key] = now

            if self.enabled and not replay:
                self.send(text, raw)
            else:
                self.log("[OFF·전송안함] 보냈을 문구: %-18s <= %s" % (text, raw))

    # ── 전송 ───────────────────────────────────────────────────
    def hold(self, text, reason):
        self.stats["held"] += 1
        self.log("[보류] %s — %s" % (text, reason))

    def send(self, text, raw):
        try:
            box = self.target_box
            if box is None or not win32gui.IsWindow(box.handle):
                box = self.attach_target()
            if get_text_length_fast(box.handle) > 0:
                self.hold(text, "1:N 입력창에 작성 중인 글이 있음")
                return
            t0 = time.perf_counter()
            if get_focused_hwnd() != box.handle:
                box.click_input()
            box.type_keys(escape_for_type_keys(text), with_spaces=True, pause=0.01)
            typed = get_text_fast(box.handle).strip()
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
                self.log("[경고] Enter 후에도 1:N 입력창이 비지 않음 — 이 창은 Enter로 전송이 안 될 수 "
                         "있음. 전송 OFF 후 확인 필요")
        except Exception as e:
            self.hold(text, "전송 실패: %s (화면 잠금 중이면 잠금 해제 후 들어오는 호가부터 다시 보냄)" % e)


# ── 실행 모드 ──────────────────────────────────────────────────────
def console_log(msg):
    line = "[%s] %s" % (ts(), msg)
    print(line, flush=True)
    write_log_file(line)


def run_replay(n_lines):
    fw = Forwarder(console_log, can_send=False)
    fw.bonds.refresh()
    console_log("전달 종목 목록: %s" % (", ".join(sorted(fw.bonds.bonds)) or "(비어있음)"))
    h = find_history_box(find_room_window(SOURCE_ROOM_TITLE)).handle
    lines = get_text_fast(h).split("\r\n")[-n_lines:]
    console_log("[replay] 블커본드 최근 %d줄로 시험 (전송 안 함, 중복 생략도 안 함)" % len(lines))
    fw.handle_lines(lines, replay=True)
    console_log("[replay 결과] 호가 인식 %(detected)d건 / 목록외 %(offlist)d건" % fw.stats)


def run_dry(seconds):
    fw = Forwarder(console_log, can_send=False)
    end = time.time() + seconds
    console_log("[dry] %d초간 실시간 감지만 (전송 안 함)" % seconds)
    while time.time() < end:
        try:
            fw.poll()
        except Exception as e:
            console_log("[오류] %s" % e)
        time.sleep(POLL_MS / 1000)
    console_log("[dry 결과] 호가 인식 %(detected)d건 / 목록외 %(offlist)d건" % fw.stats)


def run_gui(smoke_seconds=None):
    import tkinter as tk

    root = tk.Tk()
    root.title("케이본드 1:N 호가 전달기")
    root.geometry("640x460")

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

    fw = Forwarder(log, can_send=True)

    def refresh_button():
        if fw.enabled:
            btn.config(text="전송 ON   (누르면 OFF)", bg="#2e7d32", fg="white", activebackground="#1b5e20")
        else:
            btn.config(text="전송 OFF   (누르면 ON)", bg="#757575", fg="white", activebackground="#616161")

    def toggle():
        fw.set_enabled(not fw.enabled)
        refresh_button()

    btn.config(command=toggle)
    refresh_button()
    log("시작 — 전송은 OFF 상태로 시작합니다. 받는 사람은 1:N 창에 체크된 사람들입니다.")
    if not is_admin():
        log("[경고] 관리자 권한이 아님 — 이 상태로는 ON이 거부됩니다(감지·로그는 됨)")

    def tick():
        try:
            fw.poll()
        except Exception as e:
            log("[오류] %s" % e)
        s = fw.stats
        stats_var.set("감시: %s → 보낼 곳: %s   |   인식 %d · 전송 %d · 보류 %d · 목록외 %d   |   종목: %s" % (
            SOURCE_ROOM_TITLE, TARGET_WINDOW_TITLE, s["detected"], s["sent"], s["held"], s["offlist"],
            ", ".join(sorted(fw.bonds.bonds)) or "(없음)"))
        root.after(POLL_MS, tick)

    root.after(10, tick)
    if smoke_seconds:
        root.after(int(smoke_seconds * 1000), root.destroy)
    root.mainloop()
    return fw


def main():
    ap = argparse.ArgumentParser(description="케이본드 블커본드 → 1:N 호가 전달기")
    ap.add_argument("--replay", type=int, metavar="N", help="블커본드 최근 N줄로 시험(전송 안 함)")
    ap.add_argument("--dry-seconds", type=int, metavar="S", help="S초간 실시간 감지만(전송 안 함)")
    ap.add_argument("--gui-smoke", type=float, metavar="S", help=argparse.SUPPRESS)  # 개발용: 창 띄웠다 S초 뒤 닫기
    args = ap.parse_args()

    if args.replay:
        run_replay(args.replay)
        return
    if args.dry_seconds:
        run_dry(args.dry_seconds)
        return
    if not ensure_single_instance("forwarder"):
        print("이미 kbond_forwarder.py가 실행 중입니다 — 1:N 상대방에게 중복 전송되는 걸 막기 위해 종료합니다.")
        sys.exit(1)
    run_gui(smoke_seconds=args.gui_smoke)


if __name__ == "__main__":
    main()
