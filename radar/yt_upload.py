"""유튜브 자동 업로드 (YouTube Data API v3).

업로드 키트(JSON 목록) → 채널별로 영상 올리고 제목·설명·예약 공개 시각까지 넣는다.
  키트 한 줄: {"ch": "crew"|"ai", "file": "/경로/영상.mp4", "title": "...", "desc": "...", "publish_at": "2026-10-15T07:40:00+09:00"}

준비 (한 번만)
  1. 구글 클라우드 콘솔에서 OAuth 클라이언트(데스크톱 앱) JSON을 받아 data/yt_client_secret.json 에 둔다 (git에 안 올라감)
  2. python -m radar yt-login crew  → 브라우저에서 bbibik.crew 계정 로그인 → "삐빅 크루" 채널 선택
     python -m radar yt-login ai    → 같은 계정, "삐빅 AI" 채널 선택
     토큰은 data/yt_token_<채널>.json 에 저장되고, 어느 채널인지 확인해서 보여 준다
사용
  python -m radar yt-upload 키트.json            → 실제 업로드
  python -m radar yt-upload 키트.json --dry      → 무엇을 올릴지 목록만 확인

주의: 유튜브 심사(API 감사)를 통과하기 전에는 API로 올린 영상이 모두 '비공개'로 잠긴다.
      심사 전에는 --private-test 로 비공개 테스트만 하고, 실제 공개는 손으로 예약한다.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

from .shorts import ROOT

DATA = ROOT / "data"
SECRET = DATA / "yt_client_secret.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly",
          "https://www.googleapis.com/auth/youtube.force-ssl"]   # force-ssl: 올린 영상의 제목·설명·공개 상태 수정
CATEGORY = {"ai": "28", "crew": "26"}      # 28 과학기술, 26 노하우/스타일
EXPECT = {"ai": "삐빅 AI", "crew": "삐빅 크루"}


def _token(ch: str) -> Path:
    return DATA / f"yt_token_{ch}.json"


def _service(ch: str):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    p = _token(ch)
    if not p.exists():
        raise SystemExit(f"'{ch}' 채널 로그인이 안 돼 있습니다 → python -m radar yt-login {ch}")
    creds = Credentials.from_authorized_user_file(str(p), SCOPES)
    if not creds.valid:
        creds.refresh(Request())
        p.write_text(creds.to_json())
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def login(ch: str) -> str:
    """브라우저 로그인 → 토큰 저장 → 어느 채널로 연결됐는지 돌려준다."""
    from google_auth_oauthlib.flow import InstalledAppFlow
    if ch not in EXPECT:
        raise SystemExit("채널은 crew 또는 ai")
    if not SECRET.exists():
        raise SystemExit(f"OAuth 클라이언트 파일이 없습니다 → {SECRET}")
    flow = InstalledAppFlow.from_client_secrets_file(str(SECRET), SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", authorization_prompt_message="브라우저에서 로그인 후 '{}' 채널을 고르세요".format(EXPECT[ch]))
    _token(ch).write_text(creds.to_json())
    return whoami(ch)


def whoami(ch: str) -> str:
    r = _service(ch).channels().list(part="snippet", mine=True).execute()
    items = r.get("items", [])
    if not items:
        return "연결된 채널 없음"
    name = items[0]["snippet"]["title"]
    ok = "✅" if name.replace(" ", "") == EXPECT[ch].replace(" ", "") else f"⚠️ 기대한 채널은 '{EXPECT[ch]}'"
    return f"{name} ({items[0]['id']}) {ok}"


def upload(kit_path: str, dry: bool = False, private_test: bool = False) -> list:
    from googleapiclient.http import MediaFileUpload
    kit = json.loads(Path(kit_path).read_text(encoding="utf-8"))
    done = []
    for it in kit:
        f = Path(it["file"]).expanduser()
        if not f.exists():
            raise SystemExit(f"파일 없음: {f}")
        when = it.get("publish_at")
        future = when and datetime.fromisoformat(when) > datetime.now().astimezone()
        status = {"privacyStatus": "private" if (future or private_test) else "public",
                  "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False}
        if future and not private_test:
            status["publishAt"] = when            # 예약: 비공개로 올리고 그 시각에 자동 공개
        body = {"snippet": {"title": it["title"][:100], "description": it["desc"][:5000],
                            "tags": [t.lstrip("#") for t in it["desc"].split() if t.startswith("#")][:15],
                            "categoryId": CATEGORY[it["ch"]], "defaultLanguage": "ko", "defaultAudioLanguage": "ko"},
                "status": status}
        print(f"[{it['ch']}] {it['title']}  →  {'비공개 테스트' if private_test else (when if future else '즉시 공개')}")
        if dry:
            continue
        req = _service(it["ch"]).videos().insert(part="snippet,status", body=body,
                                                 media_body=MediaFileUpload(str(f), chunksize=-1, resumable=True))
        res = None
        while res is None:
            _, res = req.next_chunk()
        vid = res["id"]
        locked = res.get("status", {}).get("privacyStatus") == "private" and not (future or private_test)
        print(f"   → https://youtu.be/{vid}" + ("   ⚠️ 비공개로 잠김 (API 심사 전)" if locked else ""))
        done.append({**it, "video_id": vid})
    return done


if __name__ == "__main__":
    print(upload(sys.argv[1], dry="--dry" in sys.argv))


def update(ch: str, video_id: str, title: str | None = None, desc: str | None = None, tags: list | None = None,
           privacy: str | None = None, publish_at: str | None = None) -> dict:
    """이미 올린 영상 고치기: 제목·설명·태그·공개 상태(public/private/unlisted)·예약 시각"""
    yt = _service(ch)
    cur = yt.videos().list(part="snippet,status", id=video_id).execute()["items"][0]
    sn, st = cur["snippet"], cur["status"]
    if title: sn["title"] = title[:100]
    if desc: sn["description"] = desc[:5000]
    if tags is not None: sn["tags"] = tags
    if privacy: st["privacyStatus"] = privacy
    if publish_at: st["privacyStatus"], st["publishAt"] = "private", publish_at
    body = {"id": video_id, "snippet": {k: sn[k] for k in ("title", "description", "tags", "categoryId") if k in sn},
            "status": {k: st[k] for k in ("privacyStatus", "publishAt", "selfDeclaredMadeForKids") if k in st}}
    return yt.videos().update(part="snippet,status", body=body).execute()
