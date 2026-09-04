# -*- coding: utf-8 -*-
"""
케이본드(K-Bond Messenger) 호가 확인 리액션 봇 — v0.1 (수동 입력 모드)

사용법:
    python kbond_reactor.py

프로그램이 실행되면 종목/호가/방향/수량(선택)을 입력받아 반응 문구
"{종목} {호가} ㅎㅈ" 를 '혼자만의 방'에 자동으로 입력하고 전송함.

*** 중요 (2026-09-04 확인) ***
1) 이 스크립트는 반드시 실제 로그인 세션(사용자가 직접 여는 일반 PowerShell/터미널)에서
   실행해야 함. Claude Code 툴 샌드박스에서는 마우스 커서 제어가 아예 막혀 있음
   ("There is no active desktop" 오류, SendInput도 0개 이벤트 처리).
2) 케이본드(KBondMessenger.exe)가 관리자 권한으로 실행 중이면, 일반 권한 터미널에서는
   "Not enough rights to use win32api.SetCursorPos ... run as Administrator" 오류가 남
   (UIPI — 낮은 권한 프로세스는 높은 권한 프로세스 창에 입력을 주입할 수 없음).
   → PowerShell을 **관리자 권한으로 실행**한 뒤 이 스크립트를 실행할 것.
   (2026-09-04 사용자 실사용으로 검증 완료 — 관리자 권한이면 정상 전송됨)

기획안 참고: 케이본드-키워드알림봇-기획안.md 5장(파싱 규칙), 5.5(리액션 사양)
자동 감지 모드는 kbond_watcher.py 참고.
"""

import sys

from kbond_common import (
    BOND_ALIASES,
    BOND_CODE_RE,
    DIRECTION_RE,
    send_reaction,
    warn_if_not_admin,
)


def validate_input(bond: str, quote: str, direction: str) -> list:
    """입력값 검증. 문제가 있으면 에러 메시지 리스트를 반환(빈 리스트면 통과)."""
    errors = []
    if not BOND_CODE_RE.match(bond):
        errors.append(
            "종목명 형식이 아닙니다: %r (예: 25-10, 21-2, %s)"
            % (bond, "/".join(BOND_ALIASES))
        )
    import re

    if not re.match(r"^\d{2,3}(\s+\d{2,3}\s*세트?)?$", quote):
        errors.append(
            "호가 형식이 아닙니다: %r (예: 80, 805, '80 805 세트')" % quote
        )
    if not DIRECTION_RE.match(direction):
        errors.append("방향은 +, -, 사자, 팔자 중 하나여야 합니다: %r" % direction)
        errors.append("(방향 없는 메시지는 5.4 확정 사항에 따라 감지 대상에서 제외)")
    return errors


def main():
    print("=== 케이본드 리액션 봇 (수동 입력 모드) ===")
    warn_if_not_admin()
    print("종목 예: 25-10, 21-2, 통당, 구통, 통딱, 국딱")
    print("호가 예: 80, 805, '80 805 세트'")
    print("방향 예: 사자, 팔자, +, -  (수량은 리액션에 쓰이지 않지만 기록용으로 입력)")
    print()

    bond = input("종목: ").strip()
    quote = input("호가: ").strip()
    direction = input("방향: ").strip()
    qty = input("수량(억, 생략가능): ").strip() or "100"

    errors = validate_input(bond, quote, direction)
    if errors:
        print("\n입력 오류:")
        for e in errors:
            print(" - " + e)
        sys.exit(1)

    print(
        "\n감지된 것으로 간주: 종목=%s 호가=%s 방향=%s 수량=%s억"
        % (bond, quote, direction, qty)
    )

    try:
        send_reaction(bond, quote)
    except Exception as e:
        print("\n전송 실패: %s" % e)
        print(
            "이 스크립트는 반드시 실제 로그인 세션의 일반 터미널에서 실행해야 합니다"
            "(Claude Code 툴 샌드박스에서는 마우스/키보드 제어가 막혀 있어 동작하지 않음)."
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
