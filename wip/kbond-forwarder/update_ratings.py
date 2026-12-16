# -*- coding: utf-8 -*-
"""인포맥스에서 종목별 신용등급을 받아 kbond_ratings.csv를 만듦(전달기가 등급 안 적힌 회사채 호가에 씀).

- 대상: 케이본드 종목마스터의 만기 안 된 채권(국고·통안·지방채, 유동화증권 제외).
- 항목: IMDP("BND", 표준코드, 신용평가등급 / 보증형태 / 후순위채구분).
- 인포맥스에 로그인돼 있어야 함. 조회용 엑셀을 따로(최소화) 띄우고 끝나면 닫음 — 열려 있는 엑셀은 안 건드림.
- 결과 파일은 인포맥스 데이터라 git에 안 올림.
실행: python update_ratings.py [--limit N]
예약: 윈도우 작업 스케줄러 "케이본드 등급 갱신"(매주 금요일 12:10, 2026-12-16 사용자). 결과는 kbond_ratings.log.
"""
import argparse
import csv
import datetime
import glob
import os
import re
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER_PATH = r"C:\KBond\KBondMessenger\data\msgissbondmast.txt"
OUT_PATH = os.path.join(HERE, "kbond_ratings.csv")
LOG_PATH = os.path.join(HERE, "kbond_ratings.log")  # 예약 실행(pythonw, 창 없음) 때만 씀
ITEMS = ["신용평가등급", "보증형태", "후순위채구분"]
CHUNK = 1000
SKIP_RE = re.compile(r"유동화|국고|통화안정|국민주택|재정증권|개인투자용")


def targets():
    today = datetime.date.today().isoformat()
    out = []
    with open(MASTER_PATH, encoding="cp949", errors="replace") as f:
        for line in f:
            r = [x.strip() for x in line.split("|")]
            if len(r) > 3 and r[3] >= today and r[2] in ("3000", "5000", "6000", "9999") and not SKIP_RE.search(r[1]):
                out.append((r[0], r[1], r[3]))
    return out


def clean(x):
    s = str(x).strip() if x is not None else ""
    return "" if s.startswith(("#", "...")) or s in ("0", "None") else s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()
    # 같은 PC의 다른 프로젝트에 있는, 검증된 조회용 엑셀 실행기를 그대로 씀
    hits = glob.glob(os.path.join(HERE, "..", "..", "..", "*", "wip", "*", "collect_infomax.py"))
    if not hits:
        sys.exit("collect_infomax.py(인포맥스 조회용 엑셀 실행기)를 찾지 못함")
    sys.path.insert(0, os.path.dirname(hits[0]))
    import pywintypes
    from collect_infomax import start_probe, wait_functions_ready

    def com(fn):
        for _ in range(120):
            try:
                return fn()
            except pywintypes.com_error:
                time.sleep(0.5)
        raise RuntimeError("조회용 엑셀이 응답하지 않음")

    bonds = targets()[:args.limit]
    print("대상 %d종목" % len(bonds), flush=True)
    rows, t0 = [], time.time()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        wb = start_probe(tmp, prefix="probe_rating")
        try:
            ws = com(lambda: wb.Worksheets(1))
            if not wait_functions_ready(ws):
                raise RuntimeError("인포맥스 엑셀 함수가 준비되지 않음(로그인 확인)")
            for b0 in range(0, len(bonds), CHUNK):
                part = bonds[b0:b0 + CHUNK]
                n = len(part)
                com(lambda: ws.Cells.ClearContents())
                com(lambda: setattr(ws.Range("B1:D1"), "Value", (tuple(ITEMS),)))
                com(lambda: setattr(ws.Range("A2:A%d" % (n + 1)), "Value", tuple((b[0],) for b in part)))
                com(lambda: setattr(ws.Range("B2:D%d" % (n + 1)), "Formula", '=IMDP("BND",$A2,B$1)'))
                last, same, t1 = None, 0, time.time()
                while time.time() - t1 < 120:  # 값이 더 안 변할 때까지
                    time.sleep(2)
                    v = com(lambda: ws.Range("A2:D%d" % (n + 1)).Value2)
                    pending = sum(str(x).startswith("...") for r in v for x in r[1:])
                    sig = (pending, sum(bool(clean(x)) for r in v for x in r[1:]))
                    same = same + 1 if sig == last else 0
                    last = sig
                    if same >= 2 and (pending == 0 or same >= 8):
                        break
                for b, r in zip(part, v):
                    if r[0] != b[0]:
                        raise RuntimeError("행이 어긋남: %s %s" % (b, r))
                    rows.append([*b, *map(clean, r[1:])])
                print("%d/%d  등급 있음 %d  (%.0f초)" % (len(rows), len(bonds), sum(bool(r[3]) for r in rows), time.time() - t0), flush=True)
        finally:
            try:
                com(lambda: wb.Close(SaveChanges=False))
            except Exception as e:
                print("조회용 엑셀 닫기 실패:", e)
    got = sum(bool(r[3]) for r in rows)
    if not args.limit and got < len(rows) * 0.3:  # 통신 장애 등으로 빈 표가 되면 쓰던 파일을 지킴
        sys.exit("등급이 %d/%d종목뿐이라 저장하지 않음" % (got, len(rows)))
    out = OUT_PATH + (".sample" if args.limit else "")
    with open(out + ".tmp", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["표준코드", "종목명", "만기일", "등급", "보증형태", "후순위", "조회일 " + datetime.date.today().isoformat()])
        w.writerows(rows)
    os.replace(out + ".tmp", out)
    print("저장: %s (%d종목, 등급 있음 %d)" % (out, len(rows), got))


if __name__ == "__main__":
    if sys.stdout is None:
        sys.stdout = sys.stderr = open(LOG_PATH, "a", encoding="utf-8", buffering=1)
        print("\n=== %s 예약 실행" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    main()
