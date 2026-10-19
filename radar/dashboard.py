"""업로드 대시보드: briefs/uploads/*.json + 유튜브 실제 상태 → manifest.json → bbibik.pages.dev/dashboard 배포.

사용: python -m radar dashboard
"""
import glob
import json
import subprocess
from pathlib import Path

from .shorts import ROOT
from .yt_upload import _service

SITE_PROJECT = "bbibik"


def _collect() -> dict:
    items = {}
    for f in sorted(glob.glob(str(ROOT / "briefs" / "uploads" / "*.json"))):
        try:
            data = json.loads(Path(f).read_text(encoding="utf-8"))
        except Exception:
            continue
        for it in data:
            if "title" in it and it.get("publish_at"):
                items[it["title"].strip()] = it
    return items


def _youtube_titles() -> dict:
    out = {}
    for ch in ("crew", "ai"):
        yt = _service(ch)
        up = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        page, all_items = None, []
        for _ in range(10):
            r = yt.playlistItems().list(part="snippet", playlistId=up, maxResults=50, pageToken=page).execute()
            all_items += r["items"]
            page = r.get("nextPageToken")
            if not page:
                break
        ids = [i["snippet"]["resourceId"]["videoId"] for i in all_items]
        for i in range(0, len(ids), 50):
            for v in yt.videos().list(part="status,snippet", id=",".join(ids[i:i + 50])).execute()["items"]:
                out[v["snippet"]["title"].strip()] = {"video_id": v["id"], "privacy": v["status"]["privacyStatus"], "publishAt": v["status"].get("publishAt")}
    return out


def build() -> Path:
    items = _collect()
    yt = _youtube_titles()
    rows = []
    for title, it in items.items():
        y = yt.get(title)
        date, time = it["publish_at"][:10], it["publish_at"][11:16]
        status, url = "none", None
        if y:
            url = f"https://youtu.be/{y['video_id']}"
            status = "public" if y["privacy"] == "public" else ("scheduled" if y.get("publishAt") else "private")
        rows.append({"date": date, "time": time, "ch": it["ch"], "title": title, "yt_status": status, "yt_url": url})
    rows.sort(key=lambda r: (r["date"], r["time"]))
    p = ROOT / "public-site" / "uploads" / "manifest.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def deploy():
    manifest = build()
    site = ROOT / "public-site"
    subprocess.run(["npx", "--yes", "wrangler", "pages", "deploy", str(site), "--project-name", SITE_PROJECT,
                    "--branch", "main", "--commit-dirty=true"], cwd=ROOT, check=True)
    print(f"대시보드: https://bbibik.pages.dev/dashboard  ({len(json.loads(manifest.read_text(encoding='utf-8')))}건)")
