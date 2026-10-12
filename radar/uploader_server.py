"""BBIBIK Uploader 로컬 서버 — 업로드 화면(https://bbibik.pages.dev/app/)이 이 맥의 서버를 불러 쓴다.

화면은 공개 사이트에, 키·토큰·영상 파일은 이 맥에만 있다. 서버는 127.0.0.1에서만 열리고
우리 사이트(bbibik.pages.dev)에서 온 요청만 받는다.
사용: python -m radar uploader   → 서버 켜고 업로드 화면을 브라우저로 연다
"""
import json
import mimetypes
import subprocess
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import tt_upload as tt
from .shorts import ROOT

PORT = 8791
ORIGIN = "https://bbibik.pages.dev"
APP = f"{ORIGIN}/app/"
QUEUE = ROOT / "briefs" / "uploads" / "queue.json"
PENDING = {}                       # state → (채널, verifier)
LOCK = threading.Lock()


def _videos() -> list:
    items = json.loads(QUEUE.read_text(encoding="utf-8")) if QUEUE.exists() else []
    out = []
    for i, it in enumerate(items):
        f = Path(it["file"]).expanduser()
        if not f.exists():
            continue
        dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                             capture_output=True, text=True).stdout.strip()
        out.append({"id": i, "ch": it["ch"], "title": it["title"], "caption": (it["title"] + "\n\n" + it.get("desc", ""))[:2200],
                    "duration": round(float(dur or 0), 1), "file": str(f)})
    return out


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _cors(self):
        origin = self.headers.get("Origin", "")
        if origin == ORIGIN:
            self.send_header("Access-Control-Allow-Origin", ORIGIN)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def _json(self, code: int, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code); self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()

    def _allowed(self) -> bool:
        o = self.headers.get("Origin")
        if o and o != ORIGIN:
            self._json(403, {"error": "허용되지 않은 사이트"}); return False
        return True

    def do_GET(self):
        if not self._allowed():
            return
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path == "/api/ping":
                return self._json(200, {"ok": True})
            if u.path == "/api/accounts":
                acc = {}
                for ch in ("crew", "ai", "test"):
                    try:
                        info = tt.creator(ch)
                        acc[ch] = {"connected": True, "nickname": info.get("creator_nickname"), "username": info.get("creator_username"),
                                   "avatar": info.get("creator_avatar_url")}
                    except BaseException:
                        acc[ch] = {"connected": False}
                return self._json(200, acc)
            if u.path == "/api/login":
                url, state, verifier = tt.auth_url(q["ch"])
                with LOCK:
                    PENDING[state] = (q["ch"], verifier)
                return self._json(200, {"url": url})
            if u.path == "/api/callback":
                with LOCK:
                    ch, verifier = PENDING.pop(q.get("state", ""), (None, None))
                if not ch:
                    return self._json(400, {"error": "로그인 요청을 찾을 수 없습니다. 업로드 화면에서 다시 연결하세요."})
                return self._json(200, {"ok": True, "ch": ch, "who": tt.exchange(ch, q["code"], verifier)})
            if u.path == "/api/creator":
                return self._json(200, tt.creator(q["ch"]))
            if u.path == "/api/videos":
                return self._json(200, [{k: v for k, v in x.items() if k != "file"} for x in _videos()])
            if u.path.startswith("/api/video/"):
                vid = int(u.path.rsplit("/", 1)[1])
                f = Path(next(x["file"] for x in _videos() if x["id"] == vid))
                data = f.read_bytes()
                self.send_response(200); self._cors()
                self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "video/mp4")
                self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
                return
            if u.path == "/api/status":
                return self._json(200, tt.post_status(q["ch"], q["publish_id"]))
            self._json(404, {"error": "없는 주소"})
        except BaseException as e:      # SystemExit 포함 — 화면에 그대로 보여 준다
            self._json(500, {"error": str(e)})

    def do_POST(self):
        if not self._allowed():
            return
        u = urlparse(self.path)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if u.path == "/api/post":
                v = next(x for x in _videos() if x["id"] == body["id"])
                ch = body["ch"]
                if body.get("mode") == "inbox":
                    pid = tt.start_post(ch, Path(v["file"]), "inbox")
                else:
                    info = tt.creator(ch)
                    if body["privacy"] not in info.get("privacy_level_options", []):
                        return self._json(400, {"error": "선택한 공개 범위를 이 계정에서 쓸 수 없습니다"})
                    if v["duration"] > info.get("max_video_post_duration_sec", 600):
                        return self._json(400, {"error": "영상이 이 계정의 최대 길이를 넘습니다"})
                    com = body.get("commercial", {})
                    post_info = {"title": body["caption"][:2200], "privacy_level": body["privacy"],
                                 "disable_comment": not body.get("allow_comment"), "disable_duet": not body.get("allow_duet"),
                                 "disable_stitch": not body.get("allow_stitch"), "video_cover_timestamp_ms": 500,
                                 "brand_content_toggle": bool(com.get("branded")), "brand_organic_toggle": bool(com.get("your_brand")),
                                 "is_aigc": bool(body.get("is_aigc", True))}
                    pid = tt.start_post(ch, Path(v["file"]), "direct", post_info)
                return self._json(200, {"publish_id": pid})
            self._json(404, {"error": "없는 주소"})
        except BaseException as e:
            self._json(500, {"error": str(e)})


def serve(open_app: bool = True):
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    print(f"BBIBIK Uploader 서버 켜짐 → {APP}  (끄려면 Ctrl+C)")
    if open_app:
        threading.Timer(0.8, lambda: webbrowser.open(APP)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
