#!/usr/bin/env python3
"""winning.json에 동행복권 최신 회차를 추가합니다.

사용법:
    python3 update_winning.py              # 같은 폴더의 winning.json 갱신
    python3 update_winning.py --dry-run    # 저장하지 않고 새 회차만 출력
    python3 update_winning.py path/to/winning.json

- Python 3.8 이상, 표준 라이브러리만 사용 (pip 설치 불필요)
- 동행복권 사이트의 회차 조회 요청을 사용합니다. 사이트가 바뀌면 BASE_URL/필드명 수정이 필요합니다.
- 서버 부담을 줄이려고 요청 사이에 1초씩 쉽니다.
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

BASE_URL = "https://www.dhlottery.co.kr/lt645/selectPstLt645InfoNew.do?srchDir=center&srchLtEpsd={}"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "X-Requested-With": "XMLHttpRequest",
    "Referer": "https://www.dhlottery.co.kr/lt645/result",
    "Accept": "application/json",
}
MAX_LOOPS = 10  # 한 번 실행에 최대 10번 요청 (회차 약 40개분)


def fetch_rounds(center_round):
    """center_round 기준 앞뒤 회차 목록(최대 10개)을 받아 dict 리스트로 반환."""
    req = urllib.request.Request(BASE_URL.format(center_round), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as res:
        body = res.read().decode("utf-8")
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        raise RuntimeError("JSON이 아닌 응답을 받았습니다. 접속 차단이나 사이트 변경을 확인하세요.\n" + body[:300])

    items = ((data or {}).get("data") or {}).get("list") or []
    rounds = []
    for x in items:
        d = str(x["ltRflYmd"])
        rounds.append({
            "round": int(x["ltEpsd"]),
            "date": f"{d[:4]}-{d[4:6]}-{d[6:8]}",
            "numbers": sorted(int(x[f"tm{i}WnNo"]) for i in range(1, 7)),
            "bonus": int(x["bnsWnNo"]),
        })
    return rounds


def is_valid(d):
    nums = d["numbers"]
    return (
        d["round"] > 0
        and len(nums) == 6
        and len(set(nums)) == 6
        and all(1 <= n <= 45 for n in nums)
        and 1 <= d["bonus"] <= 45
        and d["bonus"] not in nums
    )


def save(path, draws):
    draws = sorted(draws, key=lambda d: -d["round"])
    lines = ",\n".join("  " + json.dumps(d, ensure_ascii=False, separators=(", ", ": ")) for d in draws)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text("[\n" + lines + "\n]\n", encoding="utf-8")
    tmp.replace(path)  # 쓰기 도중 실패해도 기존 파일이 깨지지 않도록 교체 방식으로 저장


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry_run = "--dry-run" in sys.argv
    path = Path(args[0]) if args else Path(__file__).with_name("winning.json")

    existing = json.loads(path.read_text(encoding="utf-8"))
    by_round = {d["round"]: d for d in existing}
    latest = max(by_round)
    print(f"현재 최신 회차: {latest}회 ({by_round[latest]['date']})")

    added = []
    center = latest
    for _ in range(MAX_LOOPS):
        new = [d for d in fetch_rounds(center) if d["round"] not in by_round]
        for d in new:
            if not is_valid(d):
                raise RuntimeError(f"{d['round']}회 데이터 형식이 이상합니다: {d}")
            by_round[d["round"]] = d
            added.append(d)
        if not new:
            break
        center = max(by_round)
        time.sleep(1)

    if not added:
        print("새 회차가 없습니다.")
        return 0

    # 회차 번호가 빠짐없이 이어지는지 확인
    missing = [r for r in range(1, max(by_round) + 1) if r not in by_round]
    if missing:
        raise RuntimeError(f"누락된 회차가 있습니다: {missing[:20]}")

    for d in sorted(added, key=lambda d: d["round"]):
        print(f"추가: {d['round']}회 {d['date']} {d['numbers']} + {d['bonus']}")

    if dry_run:
        print("--dry-run: 파일은 저장하지 않았습니다.")
    else:
        save(path, by_round.values())
        print(f"저장 완료: {path} (총 {len(by_round)}개 회차)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # 예약 실행 로그에서 원인을 바로 보이도록 출력
        print(f"[오류] {e}", file=sys.stderr)
        sys.exit(1)
