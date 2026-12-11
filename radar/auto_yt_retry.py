"""유튜브 B타입 3편 재시도 (일일 업로드 한도 때문에 못 올린 것). 여러 번 돌려도 이미 올린 건 건너뜀.
launchd(com.issue-radar.ytretry)가 2026-10-23·24일에 호출한다."""
import json
import pathlib
from datetime import datetime

from . import yt_upload as y
from .shorts import ROOT

B = pathlib.Path.home() / "Downloads/삐빅업로드/B타입_BBAI/발행예정"
ITEMS = [("2026-10-23", "발행2_딥시크성능가격"), ("2026-10-24", "오픈라우터_패턴템플릿버전"), ("2026-10-25", "발행6_오픈AI구글클라우드")]
STATE = ROOT / "data" / "yt_retry_state.json"


def main():
    st = json.loads(STATE.read_text()) if STATE.exists() else {}
    for d, n in ITEMS:
        if n in st:
            continue
        f = B / d / f"{n}.mp4"
        title, desc = f.with_suffix(".txt").read_text(encoding="utf-8").strip().split("\n", 1)
        kit = ROOT / "data" / "_retry_one.json"
        kit.write_text(json.dumps([dict(ch="ai", file=str(f), title=title, desc=desc.strip(), publish_at=f"{d}T21:00:00+09:00")], ensure_ascii=False))
        try:
            done = y.upload(str(kit))
        except BaseException as e:      # 한도 등 → 다음 호출에서 재시도
            print(datetime.now(), "실패", n, str(e)[:150])
            break
        st[n] = done[0]["video_id"]
        STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1))
        print(datetime.now(), "완료", n, st[n])


if __name__ == "__main__":
    main()
