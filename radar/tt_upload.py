"""틱톡 업로드 (TikTok Login Kit + Content Posting API).

두 가지 방식
  inbox  : 영상을 틱톡 앱 받은편지함(초안)으로 보낸다 → 탐님이 앱에서 캡션 붙이고 게시 (심사 전에도 사용)
  direct : 바로 게시 (심사 전에는 '나만 보기'로만 올라감 → 심사 통과 후 공개 게시)

준비 (한 번만)
  .env: TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET (샌드박스 키)
  python -m radar tt-login crew   → 브라우저에서 @bbibik_crew로 승인 → 콜백 페이지의 [주소 복사] 클릭
  python -m radar tt-login ai     → @bbibik_ai로 같은 과정
  복사한 주소는 클립보드에서 자동으로 읽는다 (채팅에 붙일 필요 없음). 토큰은 data/tt_token_<채널>.json
사용
  python -m radar tt-upload 키트.json [--inbox|--direct] [--dry]
"""
import base64
import hashlib
import json
import os
import secrets
import subprocess
import sys
import time
import urllib.parse
import webbrowser
from pathlib import Path

import httpx

from .shorts import ROOT

DATA = ROOT / "data"
REDIRECT = "https://bbibik.pages.dev/tiktok/callback"
SCOPES = "user.info.basic,video.upload,video.publish"
API = "https://open.tiktokapis.com/v2"
EXPECT = {"crew": "bbibik_crew", "ai": "bbibik_ai", "test": "bbibik_test"}   # test: 심사용 비공개 테스트 계정


def _keys():
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    k, s = os.environ.get("TIKTOK_CLIENT_KEY", "").strip(), os.environ.get("TIKTOK_CLIENT_SECRET", "").strip()
    if not (k and s):
        raise SystemExit(".env에 TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET 가 없습니다")
    return k, s


def _tok(ch: str) -> Path:
    return DATA / f"tt_token_{ch}.json"


def _save(ch: str, d: dict):
    d["saved_at"] = time.time()
    p = _tok(ch); p.write_text(json.dumps(d)); p.chmod(0o600)


def auth_url(ch: str) -> tuple:
    """틱톡 승인 주소 + (state, verifier) — 업로드 화면(서버)과 터미널 로그인이 함께 쓴다"""
    if ch not in EXPECT:
        raise SystemExit("채널은 crew / ai / test")
    key, _ = _keys()
    state = f"{ch}.{secrets.token_urlsafe(16)}"
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode({
        "client_key": key, "scope": SCOPES, "response_type": "code", "redirect_uri": REDIRECT, "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256"})
    return url, state, verifier


def exchange(ch: str, code: str, verifier: str) -> str:
    key, sec = _keys()
    d = httpx.post(f"{API}/oauth/token/", data={"client_key": key, "client_secret": sec, "code": code,
                   "grant_type": "authorization_code", "redirect_uri": REDIRECT, "code_verifier": verifier}, timeout=30).json()
    if "access_token" not in d:
        raise SystemExit(f"토큰 발급 실패: {d.get('error')} {d.get('error_description')}")
    _save(ch, d)
    return whoami(ch)


def login(ch: str, wait: int = 300) -> str:
    url, state, verifier = auth_url(ch)
    subprocess.run(["pbcopy"], input=b"")          # 예전에 복사한 주소를 잘못 읽지 않게 비워 둔다
    webbrowser.open(url)
    print(f"브라우저에서 @{EXPECT[ch]} 계정으로 승인 → 콜백 페이지의 [주소 복사] 를 누르세요 (최대 {wait // 60}분 대기)")
    code = None
    for _ in range(wait // 2):
        clip = subprocess.run(["pbpaste"], capture_output=True, text=True).stdout.strip()
        if clip.startswith(REDIRECT):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(clip).query)
            if q.get("state", [""])[0] != state:
                raise SystemExit("state 불일치 — 다른 로그인 창의 주소입니다. 다시 시도하세요")
            code = q.get("code", [None])[0]
            break
        time.sleep(2)
    subprocess.run(["pbcopy"], input=b"")          # 클립보드에 남은 인증 코드 지우기
    if not code:
        raise SystemExit("시간 안에 승인 주소를 못 받았습니다")
    return exchange(ch, code, verifier)


def _access(ch: str) -> str:
    p = _tok(ch)
    if not p.exists():
        raise SystemExit(f"'{ch}' 틱톡 로그인이 안 돼 있습니다 → python -m radar tt-login {ch}")
    d = json.loads(p.read_text())
    if time.time() > d["saved_at"] + d.get("expires_in", 86400) - 300:      # 액세스 토큰은 하루짜리 → 갱신
        key, sec = _keys()
        r = httpx.post(f"{API}/oauth/token/", data={"client_key": key, "client_secret": sec, "grant_type": "refresh_token",
                       "refresh_token": d["refresh_token"]}, timeout=30).json()
        if "access_token" not in r:
            raise SystemExit(f"토큰 갱신 실패 → 다시 로그인: python -m radar tt-login {ch}")
        _save(ch, r); d = r
    return d["access_token"]


def _post(ch: str, path: str, body: dict) -> dict:
    r = httpx.post(f"{API}{path}", headers={"Authorization": f"Bearer {_access(ch)}", "Content-Type": "application/json; charset=UTF-8"},
                   json=body, timeout=60).json()
    err = r.get("error", {})
    if err.get("code") not in (None, "ok"):
        raise SystemExit(f"틱톡 API 오류 {path}: {err.get('code')} — {err.get('message')}")
    return r.get("data", {})


def whoami(ch: str) -> str:
    # username은 user.info.profile 권한이 있어야 해서, 기본 권한으로 읽히는 표시 이름으로 확인한다
    r = httpx.get(f"{API}/user/info/", params={"fields": "open_id,display_name"},
                  headers={"Authorization": f"Bearer {_access(ch)}"}, timeout=30).json()
    name = r.get("data", {}).get("user", {}).get("display_name", "?")
    want = {"crew": "삐빅 크루", "ai": "삐빅 AI"}.get(ch)
    if not want:
        return f"{name} (테스트 계정)"
    return f"{name} " + ("✅" if name.replace(" ", "") == want.replace(" ", "") else f"⚠️ 기대한 계정은 '{want}'")


def creator(ch: str) -> dict:
    """게시 전 확인: 게시 가능한 공개 범위·최대 길이 등 (Direct Post 필수 단계)"""
    return _post(ch, "/post/publish/creator_info/query/", {})


def _send(upload_url: str, f: Path):
    size = f.stat().st_size
    r = httpx.put(upload_url, content=f.read_bytes(), timeout=300,
                  headers={"Content-Type": "video/mp4", "Content-Length": str(size), "Content-Range": f"bytes 0-{size - 1}/{size}"})
    if r.status_code not in (200, 201):
        raise SystemExit(f"영상 전송 실패: HTTP {r.status_code}")


def upload(kit_path: str, mode: str = "inbox", dry: bool = False) -> list:
    kit = json.loads(Path(kit_path).read_text(encoding="utf-8"))
    out = []
    for it in kit:
        f = Path(it["file"]).expanduser()
        size = f.stat().st_size
        if size > 64 * 1024 * 1024:
            raise SystemExit(f"64MB 넘는 파일은 나눠 보내기가 필요합니다: {f.name}")
        src = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}
        caption = (it["title"] + "\n\n" + it["desc"])[:2200]
        print(f"[{it['ch']}] {it['title']}  →  {'받은편지함 초안' if mode == 'inbox' else '바로 게시'}")
        if dry:
            continue
        if mode == "inbox":
            d = _post(it["ch"], "/post/publish/inbox/video/init/", {"source_info": src})
        else:
            info = creator(it["ch"])
            opts = info.get("privacy_level_options", [])
            privacy = "PUBLIC_TO_EVERYONE" if "PUBLIC_TO_EVERYONE" in opts else "SELF_ONLY"
            d = _post(it["ch"], "/post/publish/video/init/", {"source_info": src, "post_info": {
                "title": caption, "privacy_level": privacy, "disable_comment": False, "disable_duet": False,
                "disable_stitch": False, "video_cover_timestamp_ms": 500, "is_aigc": True}})
            print(f"   공개 범위: {privacy}" + ("  (심사 전이라 나만 보기)" if privacy == "SELF_ONLY" else ""))
        _send(d["upload_url"], f)
        pid = d["publish_id"]
        for _ in range(30):
            st = _post(it["ch"], "/post/publish/status/fetch/", {"publish_id": pid})
            if st.get("status") in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE", "FAILED"):
                break
            time.sleep(3)
        print(f"   상태: {st.get('status')} {st.get('fail_reason', '')}")
        out.append({**it, "publish_id": pid, "status": st.get("status")})
    return out


if __name__ == "__main__":
    print(upload(sys.argv[1], "direct" if "--direct" in sys.argv else "inbox", dry="--dry" in sys.argv))


def start_post(ch: str, f: Path, mode: str, post_info: dict | None = None) -> str:
    """영상 하나 보내기 → publish_id. mode: direct(post_info 필요) / inbox"""
    size = f.stat().st_size
    src = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}
    if mode == "inbox":
        d = _post(ch, "/post/publish/inbox/video/init/", {"source_info": src})
    else:
        d = _post(ch, "/post/publish/video/init/", {"source_info": src, "post_info": post_info})
    _send(d["upload_url"], f)
    return d["publish_id"]


def post_status(ch: str, pid: str) -> dict:
    return _post(ch, "/post/publish/status/fetch/", {"publish_id": pid})
