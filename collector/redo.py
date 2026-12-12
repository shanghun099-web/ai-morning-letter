"""지난 날 다시 요약하기: AI 가 모두 실패해서 제목만(raw, 영어 그대로) 저장된 글을 다시 요약하고 '오늘의 3줄'도 다시 만든다.

실행: python collector/redo.py                    (raw 글이 남은 날 모두)
      python collector/redo.py 2026-12-09 2026-12-10   (그날만)
      python collector/redo.py --dry               (AI 부르지 않고 어느 날 몇 개인지만)
GitHub 에서는 Actions → '소식 모으기' → Run workflow 의 '다시 요약할 날' 칸에 all 또는 날짜를 적는다.
"""
from __future__ import annotations

import sys
import time

from collect import DATA, CONF, load, make_brief, save, summarize


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry" in sys.argv
    want = set(a.strip() for x in args for a in x.split(",") if a.strip() and a.strip() != "all")
    st = load(CONF / "settings.json", {})
    total = 0
    for f in sorted((DATA / "days").glob("*.json")):
        if want and f.stem not in want:
            continue
        day = load(f, {})
        raw = [x for x in day.get("items", []) if x.get("raw")]
        if not raw:
            continue
        print(f"[{f.stem}] 다시 요약할 글 {len(raw)}개")
        if dry:
            continue
        log: list[str] = []
        summed, used = summarize(raw, st, log)
        done = [s for s in summed if not s.get("raw")]
        if not done:  # 이번에도 모두 실패 → 그날은 그대로 둔다
            print("  이번에도 요약 실패 — 그대로 둠")
            for line in log[-4:]:
                print("  ! " + line)
            continue
        new = {s["id"]: s for s in summed}
        items = []
        for x in day["items"]:
            if not x.get("raw"):
                items.append(x)
            elif x["id"] in new and not new[x["id"]].get("dropped"):
                s = new[x["id"]]
                s.pop("snippet", None)
                items.append(s)
        day["items"] = items
        brief_used = make_brief(day, st, log)
        day["items"].sort(key=lambda x: (-x["importance"], x["category"] == "tools"))
        save(f, day)
        left = sum(1 for x in day["items"] if x.get("raw"))
        total += len(done)
        print(f"  요약 {len(done)}개 (AI {used}), 남은 영어 글 {left}개, 3줄 {brief_used}")
        for line in log:
            print("  ! " + line)
        time.sleep(5)  # 무료 키 분당 한도 여유
    print(f"끝 — 모두 {total}개 다시 요약")
    return 0


if __name__ == "__main__":
    sys.exit(main())
