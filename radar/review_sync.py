"""발행 전 검토(레이더 사이트) 데이터 동기화.
  python -m radar.review_sync build      영상·일정·소재 후보 → out/site/review-data.json + out/site/review/*.mp4
  python -m radar.review_sync deploy     build 후 사이트 배포(site.deploy force)
  python -m radar.review_sync decisions  탐님이 폰에서 남긴 승인/수정요청/소재선택 읽기(Cloudflare KV)
소재 후보는 data/review_topics.json (Claude가 아침마다 채움): [{id,date,type,title,why,pattern,hot,sources}]
영상은 삐빅업로드/발행일정.xlsx 행 기준(영상 파일 경로 = 영상 파일 칸)."""
import json
import pathlib
import shutil
import subprocess
import sys

from openpyxl import load_workbook

from . import site
from .shorts import ROOT

B = pathlib.Path.home() / "Downloads/삐빅업로드"
KV_ID = "0e14fd1f051946b4be318e28d6746a74"
TOPICS = ROOT / "data" / "review_topics.json"
ENV = {**__import__("os").environ, "PATH": "/opt/homebrew/bin:/usr/bin:/bin"}


def _rows():
    ws = load_workbook(B / "발행일정.xlsx")["발행일정"]
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[0]:
            yield r


def build():
    site.SITE.mkdir(parents=True, exist_ok=True)
    vdir = site.SITE / "review"
    vdir.mkdir(exist_ok=True)
    videos, schedule = [], []
    for r in _rows():
        id_ = f"{r[0]}_{r[1].replace(':', '')}_{r[2][0]}"
        f = B / r[5]
        ytid = str(r[7] or "").rsplit("/", 1)[-1]
        schedule.append(dict(id=id_, date=r[0], time=r[1], type=r[2][0], ch=r[3], title=r[4], yt=str(r[6]), tt=str(r[8]), ytid=ytid))
        if not f.exists():
            continue
        shutil.copy2(f, vdir / f"{id_}.mp4")
        txt = f.with_suffix(".txt")
        cap = txt.read_text(encoding="utf-8").strip().split("\n", 1)[1].strip() if txt.exists() else ""
        videos.append(dict(id=id_, date=r[0], time=r[1], type=r[2][0], ch=r[3], title=r[4], caption=cap, note=r[9] or "", video=f"review/{id_}.mp4"))
    topics = json.loads(TOPICS.read_text(encoding="utf-8")) if TOPICS.exists() else []
    (site.SITE / "review-data.json").write_text(json.dumps(dict(topics=topics, videos=videos, schedule=schedule), ensure_ascii=False), encoding="utf-8")
    print(f"영상 {len(videos)} · 소재 {len(topics)} · 일정 {len(schedule)}")


def decisions():
    def wr(*a):
        return subprocess.run(["npx", "--yes", "wrangler", "kv", "key", *a, "--namespace-id", KV_ID, "--remote"],
                              capture_output=True, text=True, timeout=120, env=ENV, cwd=ROOT)
    keys = json.loads(wr("list", "--prefix", "d:").stdout or "[]")
    out = {}
    for k in keys:
        v = wr("get", k["name"]).stdout
        try:
            out[k["name"][2:]] = json.loads(v)
        except ValueError:
            pass
    for k, v in sorted(out.items()):
        print(f"{k}\t{v.get('status')}\t{v.get('note', '')}")
    if not out:
        print("아직 결정 없음")
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        site.build()
        build()
    elif cmd == "deploy":
        site.build()
        build()
        print(site.deploy(force=True))
    elif cmd == "decisions":
        decisions()
