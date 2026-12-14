# -*- coding: utf-8 -*-
"""
케이본드 자동 감지+리액션 봇 — v0.2 (테스트용: 감지는 '블커본드', 전송은 '혼자만의 방')

사용법:
    python kbond_watcher.py

'[채권] 블커본드' 방의 화면에 보이는 대화 이력을 초고속으로 폴링해 새로 올라온
메시지만 골라내고, 5장 문법(종목/호가/방향)에 맞는 메시지를 찾으면 방향을 뺀
"{종목} {호가} ㅎㅈ" 문구를 '혼자만의 방'에 자동으로 전송함(블커본드에는 아무것도
보내지 않음 — 2026-09-04 사용자 요청: "일단" 테스트로 혼자만의 방에만 리액션).

*** 왜 로컬 DB가 아니라 화면 텍스트를 읽는가 (2026-09-04 확인) ***
당초 계획(기획안 2장)은 로컬 SQLite 캐시(.edb)를 폴링하는 것이었으나, '블커본드'처럼
참여자가 많은 방은 로컬 .edb 로그 파일에 전혀 기록되지 않음(204개 로그 파일을 다
뒤져도 안 나옴). 그래서 화면에 실제 표시된 텍스트(TJvRichEdit 컨트롤)를 직접 읽는
방식으로 감지함. 읽기 전용이라 샌드박스 제약과 무관하게 빠르게 동작하지만, 전송
(리액션)은 관리자 권한 필요(kbond_reactor.py 참고) — 그래서 이 스크립트 전체를
관리자 권한 터미널에서 실행해야 함.

*** v0.2 속도 개선 (2026-09-04) ***
v0.1은 매 폴링(3초)마다 pywinauto로 창을 다시 찾고 window_text()로 전체 텍스트를
가져왔는데, 이 "창 재탐색"이 가장 큰 병목이었음. v0.2는:
  1) 창/컨트롤은 시작할 때 딱 한 번만 찾고, 이후에는 raw Win32 메시지(WM_GETTEXTLENGTH/
     WM_GETTEXT)로 직접 읽음 — 33만자 기준 실측 길이확인 <1ms, 전체읽기 ~3-6ms.
  2) 매 폴링마다 "글자 수"만 우선 확인(초경량)하고, 실제로 늘어났을 때만 전체 텍스트를
     다시 읽어 diff — 아무 일 없을 때 폴링 비용을 거의 0에 가깝게 만듦.
  3) 폴링 주기를 3초 -> %(interval)s초로 대폭 단축.
이 세 가지로 "메시지 감지"까지의 지연은 사실상 폴링 주기 수준(<0.3초)으로 줄어듦.
남은 지연은 실제 "전송"(클릭+타이핑 시뮬레이션, 대략 0.5~1초)이 대부분을 차지함 —
이건 케이본드 화면에 실제로 보이게 타이핑하는 과정이라 더 줄이면 오히려 유실 위험이
커질 수 있어 신중하게 접근할 부분(필요하면 다음 단계에서 조정).

*** v0.3 전송 지연 개선 (2026-09-04, "2초나 걸렸어" 피드백에 따른 조치) ***
전송(send_reaction) 쪽에서 매번 창을 새로 찾던 것(감지 쪽과 똑같은 병목)을 없앰 —
입력창(compose box)도 시작할 때 한 번 찾아두고 재사용. `pywinauto`의 기본 대기시간도
`Timings.fast()`로 줄이고, 타이핑 사이 간격도 0.02초 -> 0.01초로 줄임. 실제로 몇 ms
걸렸는지(창탐색/클릭/타이핑 각각)를 로그에 남기도록 해서, 그래도 느리면 정확히 어느
단계가 느린지 바로 알 수 있게 함.

*** v0.4 클릭 생략 (2026-09-04, 사용자 제안) ***
"방을 미리 띄워놓고 커서가 이미 입력창에 있으면 클릭 없이 바로 타이핑하면 더
빠르지 않냐"는 제안 반영 — `GetGUIThreadInfo`로 **지금 실제로 그 입력창에
포커스가 가 있는지 확인**한 뒤, 맞으면 클릭을 생략하고 바로 타이핑함(아니면
기존처럼 안전하게 클릭부터 함 — 엉뚱한 창에 타이핑하는 사고 방지). 즉 **'혼자만의
방'을 계속 열어놓고 그 입력창에 커서를 둔 채로 두시면** 매 반응마다 클릭 단계가
통째로 빠집니다. 로그에 "클릭=생략(이미포커스)"로 표시됨.

*** 알려진 한계 (v0.2, 실제 로그로 계속 보정 필요) ***
- 파싱 정규식은 2026-09-04 블커본드 실관찰 메시지 기반 1차 버전. 이번에 추가로 확인된
  변형 표기("625/63셋", "625 63 셋팔자"처럼 "세트"가 아니라 "셋"을 쓰거나 "/"로 구분하는
  경우, "23-10 +2원팔자"같은 상대가격 표기)는 아직 지원 안 함 — 매칭 안 되면 무시됨
  (오탐보다 누락이 안전하므로 의도된 동작. 필요하면 정규식을 넓히는 후속 작업 필요).
- 이력 컨트롤이 (재시작 등으로) 사라지면 자동으로 재탐색을 시도함.

*** 감시 방과 전송 방이 같을 때 (2026-09-04) ***
`kbond_common.py`의 `WATCH_ROOM_TITLE`을 `SOLO_ROOM_TITLE`과 같은 방('혼자만의 방')으로
설정하면, 봇이 보낸 리액션 자체가 같은 방 이력에 다시 나타남 — 그런데 리액션 문구
"{종목} {호가} ㅎㅈ"에는 방향(+/-/사자/팔자)이 없어서 5.5 설계상 트리거 조건(방향 필수)을
만족 못 함 → **자기 반응에 다시 반응하는 무한루프는 구조적으로 발생하지 않음**(실제
확인함: `parse_quote_message("25-10 795 ㅎㅈ")`는 None). 방향 있는 진짜 테스트 문구
(예: "25-10 80 사자")를 직접 쳐야만 반응함.

기획안 참고: 케이본드-키워드알림봇-기획안.md 5장(파싱 규칙), 5.5(리액션 사양), 9장(로드맵)
""" % {"interval": "0.3"}

import datetime
import sys
import time

import win32gui

from kbond_common import (
    SOLO_ROOM_TITLE,
    WATCH_ROOM_TITLE,
    ensure_single_instance,
    find_compose_box,
    find_history_box,
    find_room_window,
    get_text_fast,
    get_text_length_fast,
    parse_quote_message,
    send_reaction,
    strip_signature,
    warn_if_not_admin,
    CHAT_LINE_RE,
)

POLL_INTERVAL_SEC = 0.3    # 글자 수만 확인하는 주기(초경량 — 이 값을 더 줄여도 됨)
MAX_KEEP_CHARS = 20000      # 다음 비교를 위해 남겨둘 최근 텍스트 길이
MARKER_LEN = 200            # 새 텍스트에서 "어디까지 이미 처리했는지" 찾을 때 쓰는 꼬리 마커 길이
DEDUP_WINDOW_SEC = 5         # 같은 (종목,호가,방향) 반응을 이 시간 내에 중복 전송하지 않음

# 2026-12-14 수정: 예전엔 "kbond_watcher.log"(상대경로)라서, 관리자 PowerShell(시작 폴더가
# C:\Windows\System32)에서 실행하면 로그가 System32에 쌓였음 — 스크립트 폴더로 고정.
import os
LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kbond_watcher.log")


def log(msg: str):
    line = "[%s] %s" % (datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3], msg)
    print(line)
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def get_new_suffix(old_text: str, new_text: str) -> str:
    """old_text 이후에 새로 추가된 부분을 최대한 정확히 추출."""
    if not old_text:
        return ""  # 최초 실행 시에는 기존 이력에 반응하지 않음
    if new_text.startswith(old_text):
        return new_text[len(old_text):]
    marker = old_text[-MARKER_LEN:]
    idx = new_text.find(marker)
    if idx != -1:
        return new_text[idx + len(marker):]
    log("[경고] 이전 위치를 찾지 못함(이력 컨트롤이 새로고침된 것으로 보임) — 이번 폴링은 건너뜀")
    return ""


_solo_box_holder = {}  # {"box": <control>} — 리스트/딕셔너리에 담아 함수 간 최신값 공유


def resolve_solo_box():
    room = find_room_window(SOLO_ROOM_TITLE)
    box = find_compose_box(room)
    _solo_box_holder["box"] = box
    return box


def get_solo_box():
    box = _solo_box_holder.get("box")
    if box is None or not win32gui.IsWindow(box.handle):
        log("[정보] 전송 대상 입력창 재탐색")
        box = resolve_solo_box()
    return box


def process_new_lines(new_text: str, seen_reactions: dict):
    for raw_line in new_text.split("\r\n"):
        raw_line = raw_line.strip()
        if not raw_line:
            continue
        m = CHAT_LINE_RE.match(raw_line)
        if not m:
            continue  # 시스템 메시지("~님이 입장하셨습니다" 등) 등은 그냥 무시
        msg = strip_signature(m.group("msg"))
        parsed = parse_quote_message(msg)
        if not parsed:
            continue
        bond, quote, direction = parsed
        key = (bond, quote, direction)
        now = time.time()
        last = seen_reactions.get(key)
        if last is not None and now - last < DEDUP_WINDOW_SEC:
            log("중복 감지(스킵): %s" % raw_line)
            continue
        seen_reactions[key] = now

        log("감지: sender=%s msg=%r -> 종목=%s 호가=%s 방향=%s" % (
            m.group("sender"), msg, bond, quote, direction
        ))
        try:
            box = get_solo_box()
            sent_text = send_reaction(bond, quote, room_title=SOLO_ROOM_TITLE, log=log, box=box)
            log("리액션 전송됨: %r" % sent_text)
        except Exception as e:
            log("[오류] 리액션 전송 실패: %s" % e)


def resolve_history_hwnd() -> int:
    room = find_room_window(WATCH_ROOM_TITLE)
    history = find_history_box(room)
    return history.handle


def main():
    print("=== 케이본드 자동 감지+리액션 봇 v0.2 (%s 감지 -> %s 전송) ===" % (
        WATCH_ROOM_TITLE, SOLO_ROOM_TITLE
    ))
    if not ensure_single_instance("watcher"):
        print("이미 kbond_watcher.py가 실행 중입니다. 같은 메시지에 두 번 반응하는 걸 막기 위해 종료합니다.")
        print("(2026-12-14: 구버전이 안 꺼진 채 신버전을 또 띄워서 중복 반응한 사고가 실제로 있었음)")
        sys.exit(1)
    warn_if_not_admin()
    print("Ctrl+C로 종료. 로그는 %s 에도 남습니다.\n" % LOG_PATH)

    log("대상 창 탐색 중...")
    hwnd = resolve_history_hwnd()
    log("이력 컨트롤 찾음 (hwnd=%d)" % hwnd)
    resolve_solo_box()
    log("전송 대상 입력창 찾음 (미리 찾아둬서 매 전송마다 재탐색 안 함)")

    prev_text = get_text_fast(hwnd)
    prev_len = len(prev_text)
    log("감시 시작 — 기존 이력(%d자)은 무시하고 이 시점 이후 새 메시지만 처리합니다." % prev_len)

    seen_reactions = {}

    while True:
        try:
            if not win32gui.IsWindow(hwnd):
                log("[경고] 이력 컨트롤 핸들이 무효화됨 — 재탐색 시도")
                hwnd = resolve_history_hwnd()
                prev_text = get_text_fast(hwnd)
                prev_len = len(prev_text)
                time.sleep(POLL_INTERVAL_SEC)
                continue

            cur_len = get_text_length_fast(hwnd)
            if cur_len != prev_len:
                cur_text = get_text_fast(hwnd)
                new_suffix = get_new_suffix(prev_text, cur_text)
                if new_suffix:
                    process_new_lines(new_suffix, seen_reactions)
                prev_text = cur_text[-MAX_KEEP_CHARS:] if len(cur_text) > MAX_KEEP_CHARS else cur_text
                prev_len = cur_len

        except KeyboardInterrupt:
            raise
        except Exception as e:
            log("[오류] 폴링 실패(다음 주기에 재시도): %s" % e)

        time.sleep(POLL_INTERVAL_SEC)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n종료합니다.")
        sys.exit(0)
