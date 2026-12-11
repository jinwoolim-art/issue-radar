"""씬 스타일 숏폼 — 주 1회 "실전편" 전용 포맷.

메인 포맷(shorts_anim)과 다른 점: 로봇이 연기하지 않고 구석 워터마크로만 남고,
한 장면에 하나의 사실만, 글자는 훨씬 크게, 실제 화면을 흉내 낸 목업으로 보여 준다.
모든 움직임은 **멘트(내레이션)에 맞춰** 터진다 — 그림만 봐도, 소리만 들어도 내용이 전달되게.
ai__scene류 계정을 참고해 2026-10-19 탐님과 함께 정한 포맷.

채널별 비주얼 테마 (2026-10-20 확정, THEME 딕셔너리 참고)
  삐빅 AI   — 순블랙 배경 + 메시 글로우 블롭 + frosted glass 카드, 메인 컬러 퍼플(가끔만 레드로 경고)
  삐빅 크루 — 연그레이 배경 + 뉴모닉(입체 눌림) 카드, 메인 컬러 오렌지
둘 다 레이아웃·애니메이션 로직은 동일하고 색·카드 질감만 다르다 (body.theme-ai / body.theme-crew로 CSS 분기).

애니메이션 두 가지 기본 틀
  "단어 팝인"  — 글자 뭉치를 단어 단위로 나눠, 말하는 순간 통통 튀며 나타남 (훅 제목, 목업 타이핑, 흐름도 제목)
  "진행 애니메이션" — 막대가 차오르고, 숫자가 세어 올라가고, 화살표가 그어짐 (증거의 막대그래프, 흐름도의 화살표)
둘 다 장면표에 시간을 직접 적지 않는다 — 글자 수 비율로 멘트 길이 안에 자동 배분한다 (shorts_anim의 자막 타이밍과 같은 방식).

장면 종류
  evidence — "어려운 근거" 한 장. 실제 캡처 이미지(공식 문서·벤치마크·다이어그램)를 복잡한 그대로 짧게 보여줌.
           용어를 안 풀고 그대로 — "이런 근거가 있다"는 신뢰 신호. (image, kicker, source, narration)
           2026-10-20 탐님 피드백: 복잡해 보이는 자료를 먼저 보여줘야 그 다음 쉬운 설명이 "내가 대신 풀어준다"는 신뢰로 이어짐.
  hook   — 큰 글자 한 덩어리, 단어 팝인 (text, narration) — "근데 쉽게 말하면" 같은 전환 문구로도 씀
           ⚠️ 2026-10-20 탐님 피드백: 텍스트만 있으면 "노래방 자막"처럼 보임. 멘트가 숫자·비교·개념을
           말하면 "visual" 필드로 작은 그래픽 부품을 같이 띄울 것 — 듣는 정보=보는 정보가 되지 않게.
           visual = {"type": "badge|compare|ring|bars|nodes|icons|toggle", ...} (아래 VISUAL 참고)
  mockup — 앱 화면 목업, 키커는 단어 팝인 + 줄마다 타이핑 (kicker, path, prompt_label, text_lines[], foot, narration)
  proof  — 막대그래프 전/후 비교 (headline, before{label,value}, after{label,value}, note, foot, narration)
           ⚠️ value는 숫자로 끝나야 카운트업됨(예 "1,500자"). 꾸며낸 통계 금지 — 출처로 확인된 숫자만.
  flow   — 화살표로 이어진 단계, 카드가 순서대로 통통 튀며 등장 + 화살표가 그어짐
           (kicker, title, steps[{label,sub?,hi?,w?}], foot, narration) — 여러 단계짜리 소재에만
  memo   — 말 없는 마지막 총정리 카드 (항목이 순서대로 올라옴, shorts_anim과 같은 형태. 종이색 카드는 채널 불문 고정,
           왼쪽 테두리 트림 색만 채널 액센트를 따름)

모든 장면 공통: "source" 필드(선택) — 화면 구석에 작은 출처 라벨을 자동으로 붙인다 (예: "OpenAI 공식 평가 · 2026.10").
실전편 제작 순서는 feedback_content_depth_checklist 메모리 참고: 소재 조사 → 근거 이미지 확보 → evidence 장면 → 쉬운 장면들.

VISUAL — hook 장면에 끼워 넣는 재사용 그래픽 부품 7종 (2026-10-20 탐님과 합의한 "스타일 시스템").
멘트가 숫자/비교/목록/연결을 말하는 장면엔 반드시 이 중 하나를 골라 붙인다.
  badge   — 큰 숫자 + 라벨, 카운트업. {"type":"badge","value":"2배","label":"지능지수 차이"}
  compare — 좌우 비교 카드 + VS, 체크/엑스. {"type":"compare","left":{"label":"...","note":"...","bad":true},"right":{"label":"...","note":"...","good":true}}
  ring    — 원형 진행률 + 중앙 퍼센트. {"type":"ring","pct":80,"label":"감지율"}
  bars    — 작은 막대 여러 개, 순서대로 올라옴. {"type":"bars","items":[{"label":"10월","value":40},...]}  (value는 0~100)
  nodes   — 점 2~4개를 선으로 연결(선이 그어짐). {"type":"nodes","items":["Claude","MCP","Slack"]}
  icons   — 아이콘+라벨이 순서대로 팝인. {"type":"icons","items":[{"icon":"check","label":"무료"},...]}
  toggle  — 스위치/슬라이더가 한쪽에서 다른쪽으로 이동. {"type":"toggle","options":["기본","최고"],"active":1}

사용: python -m radar scene briefs/shorts/파일.json → out/shorts/파일-scene.mp4
"""
import json
import math
import re
import subprocess
import wave
from pathlib import Path

from .shorts import OUT, ROOT, W, H, _run
from .shorts_anim import SR, VOICE, _clova, _fmt, _icon

FPS = 30
TAIL = 0.45
BRAND = {"ai": ("삐빅 AI", "@bbibik_ai"), "crew": ("삐빅 크루", "@bbibik_crew")}

# 실전편 전용 캐릭터(2026-10-20) — "삐빅이가 성장했다" 컨셉. AI 채널에만 등장, 크루는 기존 배지 유지.
# 목소리도 실전편 전용(매일 메인 ndain은 그대로 둠). 립싱크·흔들림은 시선을 뺏는다는 피드백으로
# 걷어내고 정지 사진 한 장("open" = 입 벌린 컷)만 로고처럼 고정 배치.
AVATAR = {"open": "data/avatar/mouth_open.png"}
VOICE_CHAR = {"speaker": "nara", "speed": "-3"}   # 2026-10-20 탐님 확정 — 랩처럼 빠르게, 결론부도 같은 속도 유지

# 채널별 비주얼 테마 토큰 (2026-10-20 확정) — 레이아웃은 공통, 색·카드 질감만 여기서 갈라짐
THEME = {
    "ai": {
        "bg": "#07060B", "text": "#F5F5F7", "muted": "rgba(245,245,247,.55)", "faint": "rgba(245,245,247,.32)",
        "accent": "#8B5CF6", "accent2": "#B59CFF", "bad": "#FF6B6B",
        "grad": "linear-gradient(90deg,#8B5CF6,#B59CFF)", "badge_grad": "linear-gradient(135deg,#8B5CF6,#5B2FD1)",
        "card": "rgba(255,255,255,.05)", "card_b": "rgba(255,255,255,.14)", "track": "rgba(255,255,255,.08)",
        "field_bg": "rgba(0,0,0,.22)", "chrome": "rgba(255,255,255,.04)",
    },
    "crew": {
        "bg": "#E7E4DD", "text": "#3A372E", "muted": "#827C6D", "faint": "#A39D8E",
        "accent": "#E2672A", "accent2": "#F2954B", "bad": "#C4523A",
        "grad": "linear-gradient(90deg,#F2954B,#E2672A)", "badge_grad": "linear-gradient(135deg,#F2954B,#E2672A)",
        "card": "#E7E4DD", "card_b": "rgba(150,144,124,.35)", "track": "#DAD6CB",
        "field_bg": "rgba(0,0,0,.055)", "chrome": "rgba(0,0,0,.045)",
    },
}


def _theme_css(theme: str) -> str:
    t = THEME[theme]
    return (":root{" + "".join(f"--{k.replace('_', '-')}:{v};" for k, v in t.items()) + "}")


def _blobs(theme: str) -> str:
    """ai 테마 전용 배경 메시 글로우 블롭 2개. 크루(뉴모닉)는 블롭 없음."""
    if theme != "ai":
        return ""
    return ('<div class="blob" style="left:-12%;top:8%;width:46%;aspect-ratio:1;'
            'background:radial-gradient(circle,var(--accent),#5B2FD1 55%,transparent 75%);opacity:.4"></div>'
            '<div class="blob" style="right:-14%;top:55%;width:42%;aspect-ratio:1;'
            'background:radial-gradient(circle,var(--accent),#5B2FD1 55%,transparent 75%);opacity:.32"></div>')


def _words(text: str) -> str:
    """글자 뭉치를 <br>로 줄바꿈 보존, 어절은 .wd span, **강조**는 .wd.hl 로."""
    lines = re.sub(r":[a-z_]+:", "", text).split("\n")
    out, inside = [], False
    for li, line in enumerate(lines):
        if li:
            out.append("<br>")
        for w in line.split():
            hot = inside or w.startswith("**") or "**" in w
            inside = (inside + w.count("**")) % 2 == 1
            w = __import__("html").escape(w.replace("**", ""))
            out.append(f'<span class="wd{" hl" if hot else ""}">{w}</span>')
    return " ".join(out).replace(" <br> ", "<br>")


def _wblk(text: str, start: float, end: float, extra_cls: str = "") -> str:
    """단어 팝인 묶음 — start~end 구간 안에서 글자 수 비율로 자동 배분."""
    return f'<span class="wblk {extra_cls}" data-start="{start:.3f}" data-end="{end:.3f}">{_words(text)}</span>'


def _img(path: str) -> str:
    """로컬 캡처 이미지를 base64로 인라인 — path는 브리프 파일 기준 상대경로 또는 절대경로."""
    import base64
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / path
    ext = p.suffix.lstrip(".").lower() or "png"
    mime = "jpeg" if ext in ("jpg", "jpeg") else ext
    return f"data:image/{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"


CSS = """
*{box-sizing:border-box;margin:0}
body{width:1080px;height:1920px;background:var(--bg);color:var(--text);overflow:hidden;position:relative;
 font-family:"Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all}
.ic{height:1.1em;width:auto;vertical-align:-0.22em;margin-right:.14em;border-radius:.2em}
.wd{display:inline-block;opacity:0}
.wd.hl{color:var(--accent2)}
.blob{position:absolute;border-radius:50%;filter:blur(60px);pointer-events:none}
.badge{position:absolute;right:52px;bottom:80px;width:64px;height:64px;border-radius:50%;background:var(--badge-grad);
 display:flex;align-items:center;justify-content:center;font-size:22px;font-weight:800;color:#fff;opacity:0}
.srcnote{position:absolute;left:52px;bottom:98px;right:140px;font-size:22px;color:var(--faint);line-height:1.4;opacity:0}

/* avatar — 실전편 캐릭터, AI 채널 전용. 2026-10-20 탐님 피드백: 립싱크·흔들림은 정신없어서
   걷어내고 정지 사진 + "BBAI" 로고로 단순화했다가, 거슬리지 않는 장식 모션(테두리 회전 하이라이트·
   반딧불이 파티클·음성 연동 은은한 글로우)은 다시 추가 — 전환 시 사라짐 없이 항상 떠 있음. */
.avatarGroup{position:absolute;right:50px;bottom:84px;display:flex;align-items:center;gap:16px}
.avatarGroup .logo{font-size:38px;font-weight:900;letter-spacing:.01em;background:var(--badge-grad);
 -webkit-background-clip:text;background-clip:text;color:transparent}
.avatarGroup .picwrap{position:relative;width:180px;height:180px;flex-shrink:0}
.avatarGroup .glow{position:absolute;inset:-36px;border-radius:50%;filter:blur(15px);
 background:radial-gradient(circle,var(--accent) 0%,transparent 70%);opacity:0}
.avatarGroup .pic{position:absolute;inset:0;width:180px;height:180px;border-radius:50%;overflow:hidden;
 border:4px solid var(--accent);box-shadow:0 14px 34px rgba(0,0,0,.5)}
.avatarGroup .pic img{width:132%;height:132%;object-fit:cover;position:relative;left:-16%;top:-16%}
.avatarGroup .ringhl{position:absolute;left:50%;top:50%;width:196px;height:196px;margin:-98px 0 0 -98px;
 pointer-events:none}
.avatarGroup .spark{position:absolute;left:50%;top:50%;width:5px;height:5px;border-radius:50%;
 background:radial-gradient(circle,#fff 0%,var(--accent2) 55%,transparent 75%);pointer-events:none;opacity:0}

/* 상단 바(topbar) — 2026-10-20 틱톡 UI 안전영역 분석 후 탐님과 확정한 기본 레이아웃.
   scene에 "topbar":{"kicker","title"} 가 있을 때만 켜짐(opt-in, 기존 장면은 영향 없음).
   아바타를 우측 하단 대신 우측 상단으로 옮기고, 우측 150px·하단 250px(틱톡 UI 자리)는 항상 비움. */
.topbar2{position:absolute;left:50px;right:220px;top:64px}
.topbar2 .kicker2{font-size:26px;font-weight:800;color:var(--accent2);letter-spacing:.02em;margin-bottom:10px;opacity:0}
.topbar2 .title2{font-size:42px;font-weight:800;line-height:1.3}
.avatarGroupTop{position:absolute;right:50px;top:64px;display:flex;flex-direction:column;align-items:center;gap:8px}
.avatarGroupTop .logo{font-size:24px;font-weight:900;background:var(--badge-grad);
 -webkit-background-clip:text;background-clip:text;color:transparent}
.avatarGroupTop .picwrap{position:relative;width:140px;height:140px;flex-shrink:0}
.avatarGroupTop .glow{position:absolute;inset:-28px;border-radius:50%;filter:blur(14px);
 background:radial-gradient(circle,var(--accent) 0%,transparent 70%);opacity:0}
.avatarGroupTop .pic{position:absolute;inset:0;width:140px;height:140px;border-radius:50%;overflow:hidden;
 border:4px solid var(--accent);box-shadow:0 14px 34px rgba(0,0,0,.5)}
.avatarGroupTop .pic img{width:132%;height:132%;object-fit:cover;position:relative;left:-16%;top:-16%}
.avatarGroupTop .ringhl{position:absolute;left:50%;top:50%;width:154px;height:154px;margin:-77px 0 0 -77px;pointer-events:none}
.avatarGroupTop .spark{position:absolute;left:50%;top:50%;width:4px;height:4px;border-radius:50%;
 background:radial-gradient(circle,#fff 0%,var(--accent2) 55%,transparent 75%);pointer-events:none;opacity:0}

/* 짧은 컷 자막 — 2026-10-20 탐님 확정: 볼드 금지, 글자 길이에 맞는 박스, 고정 위치(bottom:300),
   장면마다 흔들리지 않는 게 규칙. 문장 전체가 아니라 짧은 구 단위로 끊어서 cap 배열로 순서대로 컷 전환. */
.cap2{position:absolute;left:50px;right:220px;bottom:300px;display:flex;justify-content:center}
.cap2 span{background:rgba(0,0,0,.68);border-radius:16px;padding:16px 28px;font-size:32px;font-weight:500;
 color:#fff;white-space:nowrap;opacity:0}

/* 칩 그리드 — hook+specsheet 전용 보조 통계 2x2, 순차 스캔 하이라이트 + 연결선 지원 */
.chips{display:grid;grid-template-columns:1fr 1fr;gap:16px;position:relative}
.chip{background:var(--card);border:2px solid var(--card-b);border-radius:22px;padding:22px 26px;opacity:0;transform:translateY(14px)}
.chip .cv{font-size:34px;font-weight:900;color:var(--accent2)}
.chip .cl{font-size:19px;color:var(--muted);margin-top:4px}
.chip.active{border-color:var(--accent2);box-shadow:0 0 0 4px rgba(139,92,246,.22),0 0 26px rgba(139,92,246,.55)}
.connectline{position:absolute;inset:0;pointer-events:none;overflow:visible}

/* 카드 질감 — ai: frosted glass / crew: 뉴모닉 입체 눌림. 카드류 요소는 전부 .surf를 덧붙인다 */
body.theme-ai .surf{background:var(--card);backdrop-filter:blur(26px) saturate(150%);-webkit-backdrop-filter:blur(26px) saturate(150%);
 border:1px solid var(--card-b)}
body.theme-crew .surf{background:var(--card);box-shadow:-9px -9px 18px rgba(255,255,255,.85),9px 9px 20px rgba(150,144,124,.38)}

/* evidence — 어려운 근거: 실제 캡처 이미지를 복잡한 그대로 */
.evidence{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;flex-direction:column;padding-bottom:230px}
.evidence .kicker{padding:72px 80px 0;font-size:30px;font-weight:800;letter-spacing:.04em;color:var(--accent2);opacity:0}
.evidence .title{padding:14px 80px 0;font-size:52px;font-weight:800;line-height:1.3}
.evidence .frame{flex:1;margin:46px 60px 0;border-radius:28px;overflow:hidden;position:relative;clip-path:inset(0 100% 0 0)}
.evidence .frame .chrome{display:flex;align-items:center;gap:9px;padding:18px 24px;background:var(--chrome);border-bottom:1px solid var(--card-b)}
.evidence .frame .chrome .dot{width:12px;height:12px;border-radius:50%}
.evidence .frame .chrome .dot.r{background:#ff5f57}.evidence .frame .chrome .dot.y{background:#febc2e}.evidence .frame .chrome .dot.g{background:#28c840}
.evidence .frame .chrome .tag{margin-left:auto;font-size:22px;color:var(--muted)}
.evidence .frame .shot-wrap{position:absolute;left:0;right:0;top:56px;bottom:0;overflow:hidden}
.evidence .frame .shot{position:absolute;left:0;right:0;top:0;width:100%;height:auto}
.evidence .note{padding:34px 80px 0;font-size:28px;color:var(--muted);opacity:0}

/* topbar 모드(상단 제목+아바타 레이아웃) — 2026-10-20 확정: 화면은 패닝/크롭 없이 실제 비율 그대로,
   우측 150px·하단 250px 비움. 좌우 트리밍 금지 피드백 이후 기본값. */
.evidence.topbar-mode{display:block;padding-bottom:0}
.evidence.topbar-mode .frame{position:absolute;left:50px;right:220px;top:250px;margin:0;flex:none;height:auto}
.evidence.topbar-mode .frame .shot-wrap{position:static;overflow:visible}
.evidence.topbar-mode .frame .shot{position:static;width:100%;height:auto}
.evidence.topbar-mode .note{display:none}
.restlist{position:absolute;left:50px;right:220px;top:0}
.restlist .rl-lbl{font-size:22px;font-weight:800;color:var(--faint);letter-spacing:.04em;margin-bottom:6px;opacity:0}
.restlist .rl-row{display:flex;align-items:center;gap:18px;padding:15px 0;border-bottom:1px solid var(--card-b);opacity:0;transform:translateY(10px)}
.restlist .rl-row .rk{font-size:26px;font-weight:900;color:var(--accent2);width:42px;flex-shrink:0}
.restlist .rl-row .nm{flex:1;font-size:26px;font-weight:700}
.restlist .rl-row .tk{font-size:24px;color:var(--muted);font-variant-numeric:tabular-nums}

/* hook */
.hook{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;flex-direction:column;justify-content:center;gap:64px;padding:0 90px}
.hook .t{font-size:104px;font-weight:800;line-height:1.3;letter-spacing:-.01em}
.hook.has-v .t{font-size:80px}

/* specsheet 배경 — "가짜 복잡함 금지" 교훈 이후 패턴(2026-10-20 Design Canvas P2c):
   evidence 장면과 같은 실측 수치를 빽빽한 스펙시트로 흐리게 깔고, 그 위에 선명한 메시지를 그라데이션으로 띄움.
   ai 채널 전용(어두운 배경 전제). specsheet 필드가 있는 hook에서만 쓰임 — 숫자는 반드시 다른 장면에서 검증된 값만. */
.hook.has-spec{padding:0}
.specbg{position:absolute;left:90px;right:90px;top:180px;opacity:.5}
.specbg .lbl{font-size:24px;font-weight:800;color:var(--faint);letter-spacing:.07em;margin-bottom:20px}
.specbg .sp{display:flex;justify-content:space-between;align-items:baseline;padding:19px 0;border-bottom:1px solid var(--card-b)}
.specbg .sp .k{font-size:26px;color:var(--faint);letter-spacing:.01em}
.specbg .sp .v{font-size:29px;color:var(--accent2);font-weight:800;font-variant-numeric:tabular-nums}
.fgmask{position:relative;display:flex;flex-direction:column;gap:44px;padding:70px 90px 300px;
 background:linear-gradient(180deg,rgba(7,6,11,0) 0%,rgba(7,6,11,.88) 15%,rgba(7,6,11,.97) 50%,rgba(7,6,11,.88) 85%,rgba(7,6,11,0) 100%)}
.fgmask .t{font-size:72px;font-weight:800;line-height:1.3;letter-spacing:-.01em}

/* visual 부품 7종 — hook 장면에 끼워 넣는 재사용 그래픽 */
.visual{opacity:0;transform:translateY(16px)}

.vbadge{display:flex;flex-direction:column;align-items:flex-start;gap:8px;border-radius:28px;padding:38px 46px;width:fit-content}
.vbadge .vnum{font-size:92px;font-weight:900;color:var(--accent2);font-variant-numeric:tabular-nums}
.vbadge .vlabel{font-size:30px;color:var(--muted);font-weight:600}

.vcmp{display:flex;align-items:stretch;gap:20px}
.vcmp .vcard{flex:1;border-radius:24px;padding:32px 28px;display:flex;flex-direction:column;gap:10px;opacity:0;transform:scale(.9)}
.vcmp .vcard.bad{border-color:var(--bad)}
.vcmp .vcard.good{border-color:var(--accent)}
.vcmp .vcard .vic{font-size:36px;font-weight:900}
.vcmp .vcard.bad .vic{color:var(--bad)}
.vcmp .vcard.good .vic{color:var(--accent2)}
.vcmp .vcard .vlb{font-size:30px;font-weight:800;color:var(--text)}
.vcmp .vcard .vnt{font-size:25px;color:var(--muted)}
.vcmp .vs{align-self:center;font-size:26px;font-weight:900;color:var(--faint);padding:0 4px}

.vring{display:flex;align-items:center;gap:30px}
.vring .ringwrap{position:relative;width:176px;height:176px;flex-shrink:0}
.vring .ringwrap svg{width:176px;height:176px;transform:rotate(-90deg)}
.vring .ringwrap circle{fill:none;stroke-width:16}
.vring .ringwrap .bg{stroke:var(--track)}
.vring .ringwrap .fg{stroke:var(--accent);stroke-linecap:round}
.vring .ringwrap .vpct{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
 font-size:46px;font-weight:900;color:var(--accent2);font-variant-numeric:tabular-nums}
.vring .vlabel{font-size:30px;color:var(--muted);font-weight:600}

.vbars{display:flex;align-items:flex-end;gap:28px;height:220px}
.vbars .vcol{display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:14px;height:100%;width:118px}
.vbars .vcol .vb{width:100%;background:var(--grad);border-radius:10px 10px 4px 4px;height:0%}
.vbars .vcol .vv{font-size:30px;color:var(--accent2);font-weight:800}
.vbars .vcol .vlb{font-size:24px;color:var(--muted);text-align:center;line-height:1.3}

.vnodes{display:flex;align-items:flex-start;gap:0}
.vnodes .vnode{display:flex;flex-direction:column;align-items:center;gap:10px;width:140px;flex-shrink:0;opacity:0;transform:scale(.7)}
.vnodes .vnode .vdot{width:54px;height:54px;border-radius:50%;background:var(--card);border:2px solid var(--accent)}
.vnodes .vnode .vlb{font-size:25px;color:var(--text);font-weight:700;text-align:center}
.vnodes .vline{flex:1;height:3px;background:var(--card-b);margin-top:27px;position:relative;overflow:hidden}
.vnodes .vline .vfill{position:absolute;left:0;top:0;bottom:0;background:var(--accent);width:0%}

.vicons{display:flex;gap:18px;flex-wrap:wrap;max-width:900px}
.vicons .vitem{display:flex;align-items:center;gap:12px;border-radius:20px;padding:20px 26px;opacity:0;transform:scale(.8)}
.vicons .vitem .ic{height:1.5em}
.vicons .vitem .vlb{font-size:28px;font-weight:700;color:var(--text)}

.vtoggle{display:inline-flex;gap:14px}
.vtoggle .vopt{padding:20px 38px;font-size:30px;font-weight:700;border-radius:999px;color:var(--muted)}
.vtoggle .vopt.active{color:#17121f;background:var(--grad)!important;border-color:transparent;opacity:0;transform:scale(.85)}

/* mockup */
.mockup{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;flex-direction:column;padding-bottom:210px}
.mockup .kicker{padding:84px 80px 0;font-size:58px;font-weight:800;line-height:1.35}
.mockup .win{flex:1;display:flex;align-items:center;padding:60px 66px 0}
.mockup .win .box{width:100%;border-radius:32px;overflow:hidden;opacity:0;transform:translateY(16px) scale(.97)}
.mockup .win .path{display:flex;align-items:center;gap:10px;padding:24px 32px;border-bottom:1px solid var(--card-b);font-size:28px;color:var(--muted);opacity:0}
.mockup .win .path .dot{width:12px;height:12px;border-radius:50%;flex-shrink:0}
.mockup .win .path .dot.r{background:#ff5f57}.mockup .win .path .dot.y{background:#febc2e}.mockup .win .path .dot.g{background:#28c840}
.mockup .win .path .ptxt{margin-left:8px}
.mockup .win .body{padding:40px 38px 44px}
.mockup .win .plabel{font-size:28px;color:var(--muted);margin-bottom:18px;opacity:0}
.mockup .win .field{border:1px solid var(--card-b);border-radius:22px;padding:32px;font-size:36px;line-height:1.75;color:var(--text);background:var(--field-bg)}
.mockup .cursor{display:inline-block;width:4px;height:36px;background:var(--accent2);vertical-align:-7px;margin-left:3px;opacity:0}
.mockup .foot{padding:50px 80px 0;font-size:32px;color:var(--muted);opacity:0}

/* proof */
.proof{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;flex-direction:column;padding-bottom:210px}
.proof .headline{padding:84px 80px 0;font-size:66px;font-weight:800;line-height:1.3}
.proof .mid{flex:1;display:flex;align-items:center;padding:56px 70px 0}
.proof .panel{width:100%;border-radius:32px;padding:44px 40px 38px;display:flex;flex-direction:column;gap:40px}
.proof .row{display:flex;flex-direction:column;gap:18px;opacity:0;transform:translateY(10px)}
.proof .row .lv{display:flex;justify-content:space-between;font-size:30px;color:var(--muted)}
.proof .row .lv b{color:var(--text);font-size:32px;font-variant-numeric:tabular-nums}
.proof .row.after .lv b{color:var(--accent2);font-weight:800}
.proof .track{height:30px;border-radius:15px;background:var(--track)}
.proof .fill{height:100%;background:var(--grad);width:0%;border-radius:15px}
.proof .note{font-size:28px;color:var(--muted);opacity:0}
.proof .foot{padding:36px 80px 0;font-size:32px;color:var(--muted);opacity:0}

/* flow */
.flow{position:absolute;left:0;right:0;top:0;bottom:0}
.flow .kicker{position:absolute;left:80px;top:72px;font-size:28px;font-weight:800;letter-spacing:.04em;color:var(--accent2);opacity:0}
.flow .title{position:absolute;left:80px;top:118px;width:640px;font-size:58px;font-weight:800;line-height:1.3}
.flow .card{position:absolute;box-sizing:border-box;display:flex;align-items:center;justify-content:center;text-align:center;
 border-radius:26px;color:var(--text);font-size:32px;font-weight:700;padding:16px;opacity:0;transform:scale(.75)}
.flow .card.hi{border-color:var(--accent)!important;color:var(--accent2);font-weight:800}
.flow .sub{display:block;font-size:24px;font-weight:500;color:var(--muted);margin-top:6px}
.flow .foot{position:absolute;left:80px;right:80px;bottom:150px;font-size:32px;color:var(--muted);opacity:0}

/* memo — 크루는 기존 종이색 카드, AI는 다크+컬러뱃지(2026-10-20 Design Canvas P6b "Week at a glance") */
.memo{position:absolute;left:66px;right:66px;top:170px;bottom:150px;border-radius:40px;overflow:hidden;opacity:0}

.theme-crew .memo{background:#fbf7f0;padding:64px 58px 50px;box-shadow:0 18px 50px rgba(0,0,0,.45);display:flex;flex-direction:column;gap:30px}
.theme-crew .memo .tt{font-size:64px;font-weight:900;color:#1f1b14;line-height:1.18;border-bottom:5px dashed #d9cfb5;padding-bottom:22px}
.theme-crew .memo .it{border-left:9px solid var(--accent);padding:4px 0 4px 28px;opacity:0;transform:translateY(14px)}
.theme-crew .memo .nm{font-size:40px;font-weight:900;color:#1f1b14;line-height:1.3}
.theme-crew .memo .nm .ic{height:1.35em;vertical-align:-0.36em;margin-right:.24em}
.theme-crew .memo .ln{font-size:28px;color:#5d5545;font-weight:600;line-height:1.42;margin-top:4px}
.theme-crew .memo .ft{font-size:26px;color:#7a7060;margin-top:auto;opacity:0}

.theme-ai .memo{background:#0c0c12;border:1px solid rgba(255,255,255,.08);padding:58px 50px 40px;display:flex;flex-direction:column}
.theme-ai .memo .mhead{display:flex;align-items:center;gap:18px;margin-bottom:12px}
.theme-ai .memo .dot-logo{width:40px;height:40px;border-radius:12px;background:var(--badge-grad);flex-shrink:0}
.theme-ai .memo .mlbl{font-size:24px;font-weight:800;color:var(--muted);letter-spacing:.06em}
.theme-ai .memo .mtt{font-size:46px;font-weight:900;line-height:1.3;margin:16px 0 22px}
.theme-ai .memo .row{display:flex;gap:26px;padding:28px 0;border-bottom:1px solid rgba(255,255,255,.14);opacity:0;transform:translateY(14px)}
.theme-ai .memo .row:last-of-type{border-bottom:none}
.theme-ai .memo .row .rnum-wrap{width:72px;flex-shrink:0}
.theme-ai .memo .row .num{font-size:44px;font-weight:900;color:var(--rc);line-height:1;font-variant-numeric:tabular-nums}
.theme-ai .memo .rt{font-size:30px;font-weight:800;color:var(--text);margin-bottom:10px}
.theme-ai .memo .rl{display:flex;align-items:flex-start;gap:10px;font-size:23px;color:var(--muted);line-height:1.5;margin-top:6px}
.theme-ai .memo .rl .dot{width:6px;height:6px;border-radius:50%;background:var(--faint);margin-top:10px;flex-shrink:0}
.theme-ai .memo .ft{font-size:23px;color:var(--faint);margin-top:auto;padding-top:18px;opacity:0}
"""

JS = r"""(() => {
const SPEECH = %SPEECH%;
const VOICEENV = %VOICEENV%;   // [[시각, 0~1 음량], ...] — 캐릭터 글로우 파동용, 2026-10-20
const easeOut = x => 1 - Math.pow(1 - Math.min(Math.max(x, 0), 1), 3);
const easeBack = x => { x = Math.min(Math.max(x, 0), 1); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };

// 단어 팝인 묶음: 구간 안에서 글자 수 비율로 각 단어의 등장 시각을 미리 계산
document.querySelectorAll('.wblk').forEach(blk => {
  const start = parseFloat(blk.dataset.start) * SPEECH, end = parseFloat(blk.dataset.end) * SPEECH;
  const words = [...blk.querySelectorAll('.wd')];
  const total = words.reduce((a, w) => a + w.textContent.length, 0) || 1;
  let acc = 0;
  words.forEach(w => { w.dataset.at = start + (acc / total) * (end - start); acc += w.textContent.length; });
});
// .rv: 한 덩어리 통짜 페이드 (start~start+0.35초)
document.querySelectorAll('.rv').forEach(el => { if (!el.dataset.at) el.dataset.at = (el.dataset.frac ? parseFloat(el.dataset.frac) * SPEECH : 0); });
// .pg: 진행 애니메이션(막대·카운트업·화살표) — start/end는 SPEECH 비율
document.querySelectorAll('.pg').forEach(el => { el.dataset.s = parseFloat(el.dataset.start) * SPEECH; el.dataset.e = parseFloat(el.dataset.end) * SPEECH; });

function fmtNum(target, p) {
  const m = target.match(/[\d,]+/); if (!m) return target;
  const digits = m[0].replace(/,/g, ''); const v = Math.round(parseInt(digits, 10) * p);
  return target.replace(m[0], v.toLocaleString('en-US'));
}

window.render = (t) => {
  document.querySelectorAll('.wd').forEach(w => {
    const u = t - parseFloat(w.dataset.at), p = easeBack(u / 0.22);
    w.style.opacity = u > 0 ? 1 : 0;
    w.style.transform = `translateY(${(1 - Math.max(0, Math.min(1, u / 0.22))) * 10}px) scale(${0.82 + 0.18 * p})`;
  });
  document.querySelectorAll('.rv').forEach(el => {
    const p = easeOut((t - parseFloat(el.dataset.at)) / 0.3);
    el.style.opacity = p; if (!el.dataset.nomove) el.style.transform = `translateY(${(1 - p) * 12}px)`;
  });
  document.querySelectorAll('.pg').forEach(el => {
    const s = parseFloat(el.dataset.s), e = parseFloat(el.dataset.e), p = easeBack((t - s) / Math.max(0.05, e - s));
    const kind = el.dataset.kind;
    if (kind === 'bar') { const pct = parseFloat(el.dataset.pct || '100'); el.style.width = (Math.max(0, Math.min(1.08, p)) * pct) + '%'; }
    else if (kind === 'vbar') { const pct = parseFloat(el.dataset.pct || '100'); el.style.height = (Math.max(0, Math.min(1.08, p)) * pct) + '%'; }
    else if (kind === 'count') el.textContent = fmtNum(el.dataset.target, Math.max(0, Math.min(1, p)));
    else if (kind === 'stroke' || kind === 'ring') { const len = parseFloat(el.dataset.len); el.style.strokeDashoffset = len * (1 - Math.max(0, Math.min(1, easeOut((t - s) / Math.max(0.05, e - s))))); }
    else if (kind === 'pop') { const q = Math.max(0, Math.min(1, p)); el.style.opacity = t > s ? 1 : 0; el.style.transform = `scale(${0.75 + 0.25 * q})`; }
    else if (kind === 'pan') { const dist = parseFloat(el.dataset.dist || '0'); const q = Math.max(0, Math.min(1, easeOut((t - s) / Math.max(0.05, e - s)))); el.style.transform = `translateY(${-dist * q}px)`; }
    else if (kind === 'clipx') { const q = Math.max(0, Math.min(1, easeOut((t - s) / Math.max(0.05, e - s)))); el.style.clipPath = `inset(0 ${(1 - q) * 100}% 0 0)`; }
  });
  // 칩 순차 스캔 하이라이트 — data-hs~data-he 구간 동안만 .active (테두리 글로우 + 은은한 깜빡임)
  document.querySelectorAll('.chip[data-hs]').forEach(ch => {
    const hs = parseFloat(ch.dataset.hs) * SPEECH, he = parseFloat(ch.dataset.he) * SPEECH;
    ch.classList.toggle('active', t >= hs && t < he);
  });
  // 연결선(점선) — 실제 칩 위치를 읽어 중심끼리 L자로 이으며 점선이 흐르듯 이동(marching dashes)
  document.querySelectorAll('.connline').forEach(ln => {
    const from = document.getElementById(ln.dataset.from), to = document.getElementById(ln.dataset.to);
    const box = ln.closest('.chips');
    if (from && to && box) {
      const bb = box.getBoundingClientRect(), fb = from.getBoundingClientRect(), tb = to.getBoundingClientRect();
      const x1 = fb.left + fb.width / 2 - bb.left, y1 = fb.top + fb.height / 2 - bb.top;
      const x2 = tb.left + tb.width / 2 - bb.left, y2 = tb.top + tb.height / 2 - bb.top;
      const mx = (x1 + x2) / 2;
      ln.setAttribute('d', `M${x1} ${y1} L${mx} ${y1} L${mx} ${y2} L${x2} ${y2}`);
    }
    const s = parseFloat(ln.dataset.s) * SPEECH;
    const q = Math.max(0, Math.min(1, (t - s) / 0.25));
    ln.style.strokeDashoffset = `${-t * 18}`;
    ln.style.opacity = q * 0.9;
  });
  document.querySelectorAll('.cursor').forEach(c => {
    const on = t >= parseFloat(c.dataset.from) && t < parseFloat(c.dataset.to);
    c.style.opacity = on ? (Math.floor(t * 2.6) % 2 ? 1 : 0.15) : 0;
  });
  // 캐릭터 장식 모션 — 테두리 회전 하이라이트 + 반딧불이 파티클(루프) + 음성 연동 글로우
  const ring = document.querySelector('.ringhl');
  if (ring) ring.style.transform = `rotate(${(t * 55) % 360}deg)`;
  document.querySelectorAll('.spark').forEach(sp => {
    const ang = parseFloat(sp.dataset.ang) * Math.PI / 180, r = parseFloat(sp.dataset.r);
    const sp_ = parseFloat(sp.dataset.speed), ph = parseFloat(sp.dataset.phase);
    const bob = Math.sin(t * sp_ + ph) * 16, drift = Math.cos(t * sp_ * 0.6 + ph) * 12;
    const x = Math.cos(ang) * r + drift, y = Math.sin(ang) * r + bob;
    sp.style.transform = `translate(${x - 2.5}px, ${y - 2.5}px)`;
    const tw = (Math.sin(t * (1.1 + sp_) + ph * 2) + 1) / 2;
    sp.style.opacity = Math.max(0, tw - 0.35) * 1.5;
  });
  const glow = document.querySelector('.glow');
  if (glow && VOICEENV.length) {
    let lvl = 0;
    for (let i = 0; i < VOICEENV.length; i++) {
      if (VOICEENV[i][0] > t) {
        const a = VOICEENV[Math.max(0, i - 1)], b = VOICEENV[i];
        const q = b[0] > a[0] ? (t - a[0]) / (b[0] - a[0]) : 0;
        lvl = a[1] + (b[1] - a[1]) * Math.max(0, Math.min(1, q));
        break;
      }
      lvl = VOICEENV[i][1];
    }
    glow.style.opacity = Math.min(0.85, 0.12 + lvl * 0.68);
    glow.style.transform = `scale(${1 + lvl * 0.6})`;
  }
};
})();"""


def _voice_envelope(wav_path: Path, dur: float) -> list:
    """캐릭터 글로우 파동용 — wav의 RMS 음량을 100ms 단위로 0~1 정규화해 [[시각, 레벨], ...]로 반환.
    2026-10-20, 탐님 요청: "보이스에 따라 파장이 생기면 좋을듯함 연하게" — 입모양 전환과 달리
    상태값이 아니라 연속값이라 JS에서 보간해 은은하게(글로우 투명도·크기) 쓴다."""
    import numpy as np
    try:
        with wave.open(str(wav_path), "rb") as wf:
            sr = wf.getframerate()
            n = wf.getnframes()
            raw = wf.readframes(n)
            sampwidth = wf.getsampwidth()
            channels = wf.getnchannels()
    except Exception:
        return []
    dtype = {1: np.int8, 2: np.int16, 4: np.int32}.get(sampwidth, np.int16)
    audio = np.frombuffer(raw, dtype=dtype).astype(np.float32)
    if channels > 1:
        audio = audio.reshape(-1, channels).mean(axis=1)
    if len(audio) == 0:
        return []
    audio /= float(np.iinfo(dtype).max)
    win = max(1, int(sr * 0.1))
    n_win = max(1, len(audio) // win)
    rms = np.array([np.sqrt(np.mean(audio[i * win:(i + 1) * win] ** 2) + 1e-9) for i in range(n_win)])
    peak = float(rms.max()) or 1.0
    norm = np.clip(rms / peak, 0, 1)
    if len(norm) >= 3:   # 3칸 이동평균으로 더 "연하게"
        smoothed = norm.copy()
        smoothed[1:-1] = (norm[:-2] + norm[1:-1] + norm[2:]) / 3
        norm = smoothed
    win_dur = win / sr
    env = [[round(i * win_dur, 3), round(float(v), 3)] for i, v in enumerate(norm)]
    env.append([round(dur, 3), 0.0])
    return env


def _numval(s: str) -> float:
    m = re.search(r"[\d.]+", str(s).replace(",", ""))
    return float(m.group()) if m else 0.0


def _visual(v: dict, s: float, e: float) -> str:
    """hook 장면에 끼워 넣는 그래픽 부품 7종. s~e는 등장 구간(SPEECH 비율)."""
    vt = v["type"]
    if vt == "badge":
        return (f'<div class="visual vbadge surf rv" data-frac="{s:.3f}">'
                f'<div class="vnum pg" data-kind="count" data-target="{v["value"]}" data-start="{s:.3f}" data-end="{e:.3f}">0</div>'
                f'<div class="vlabel">{_fmt(v.get("label", ""))}</div></div>')
    if vt == "compare":
        lf, rt = v["left"], v["right"]
        s1, s2 = s, min(e, s + (e - s) * 0.6)
        def card(side, st, cls):
            ic = "✕" if side.get("bad") else ("✓" if side.get("good") else "")
            return (f'<div class="vcard {cls} surf pg" data-kind="pop" data-start="{st:.3f}" data-end="{st + 0.01:.3f}">'
                    f'<div class="vic">{ic}</div><div class="vlb">{_fmt(side["label"])}</div>'
                    f'<div class="vnt">{_fmt(side.get("note", ""))}</div></div>')
        return (f'<div class="visual vcmp rv" data-frac="{s:.3f}">'
                + card(lf, s1, "bad" if lf.get("bad") else ("good" if lf.get("good") else ""))
                + '<div class="vs">VS</div>'
                + card(rt, s2, "bad" if rt.get("bad") else ("good" if rt.get("good") else ""))
                + '</div>')
    if vt == "ring":
        r = 74
        c = round(2 * math.pi * r, 1)
        pct = v.get("pct", 0)
        return (f'<div class="visual vring rv" data-frac="{s:.3f}"><div class="ringwrap">'
                f'<svg viewBox="0 0 176 176"><circle class="bg" cx="88" cy="88" r="{r}"/>'
                f'<circle class="fg pg" data-kind="ring" data-len="{c}" data-start="{s:.3f}" data-end="{e:.3f}" '
                f'cx="88" cy="88" r="{r}" stroke-dasharray="{c}" stroke-dashoffset="{c}"/></svg>'
                f'<div class="vpct pg" data-kind="count" data-target="{pct}%" data-start="{s:.3f}" data-end="{e:.3f}">0%</div></div>'
                f'<div class="vlabel">{_fmt(v.get("label", ""))}</div></div>')
    if vt == "bars":
        items = v["items"]
        vals = [_numval(it["value"]) for it in items]
        vmax = max(vals, default=1) or 1
        vmin = min(vals, default=0)
        rng = vmax - vmin
        # 값이 서로 비슷하면(최대값의 20% 미만 차이) 막대 높이가 다 똑같아 보여 "고장난 것처럼" 읽힘 —
        # 2026-10-20 탐님 피드백 이후: 그럴 때만 바닥을 55%로 띄워 차이를 과장해서 랭킹이 눈에 보이게 함
        exaggerate = rng > 0 and rng < vmax * 0.2
        n = len(items)
        cols = []
        for i, it in enumerate(items):
            st = s + (e - s) * (i / max(n, 1)) * 0.7
            val = _numval(it["value"])
            if exaggerate:
                pct = round(100 - (vmax - val) / rng * 45)
            else:
                pct = round(val / vmax * 100)
            cols.append(f'<div class="vcol"><div class="vv pg" data-kind="count" data-target="{it["value"]}" '
                        f'data-start="{st:.3f}" data-end="{st + 0.15:.3f}">0</div>'
                        f'<div class="vb pg" data-kind="vbar" data-pct="{pct}" data-start="{st:.3f}" data-end="{st + 0.15:.3f}"></div>'
                        f'<div class="vlb">{_fmt(it["label"])}</div></div>')
        return f'<div class="visual vbars rv" data-frac="{s:.3f}">' + "".join(cols) + '</div>'
    if vt == "nodes":
        items = v["items"]
        n = len(items)
        parts = []
        for i, name in enumerate(items):
            st = s + (e - s) * (i / max(n, 1)) * 0.8
            parts.append(f'<div class="vnode pg" data-kind="pop" data-start="{st:.3f}" data-end="{st + 0.01:.3f}">'
                        f'<div class="vdot"></div><div class="vlb">{_fmt(name)}</div></div>')
            if i < n - 1:
                lst = st + 0.05
                parts.append(f'<div class="vline"><div class="vfill pg" data-kind="bar" data-pct="100" '
                            f'data-start="{lst:.3f}" data-end="{lst + 0.12:.3f}"></div></div>')
        return f'<div class="visual vnodes rv" data-frac="{s:.3f}">' + "".join(parts) + '</div>'
    if vt == "icons":
        items = v["items"]
        n = len(items)
        tiles = []
        for i, it in enumerate(items):
            st = s + (e - s) * (i / max(n, 1)) * 0.75
            tiles.append(f'<div class="vitem surf pg" data-kind="pop" data-start="{st:.3f}" data-end="{st + 0.01:.3f}">'
                        f'{_icon(it["icon"])}<div class="vlb">{_fmt(it["label"])}</div></div>')
        return f'<div class="visual vicons rv" data-frac="{s:.3f}">' + "".join(tiles) + '</div>'
    if vt == "toggle":
        opts = v["options"]
        active = v.get("active", 0)
        tiles = []
        for i, o in enumerate(opts):
            if i == active:
                tiles.append(f'<div class="vopt active surf pg" data-kind="pop" data-start="{e - 0.15:.3f}" data-end="{e - 0.14:.3f}">{_fmt(o)}</div>')
            else:
                tiles.append(f'<div class="vopt surf">{_fmt(o)}</div>')
        return f'<div class="visual vtoggle rv" data-frac="{s:.3f}">' + "".join(tiles) + '</div>'
    return ""


def _page(sc: dict, brand: tuple, speech: float, voice_env: list | None = None) -> str:
    t = sc["type"]
    theme = "ai" if brand[1].endswith("ai") else "crew"
    badge_txt = "AI" if theme == "ai" else "크루"
    topbar = sc.get("topbar")
    if t == "evidence":
        tag = sc.get("tag", "OFFICIAL SOURCE")
        img_src = _img(sc["image"])
        header = ("" if topbar else
                  f'<div class="kicker rv" data-frac="0">{_fmt(sc.get("kicker", ""))}</div>'
                  f'<div class="title">{_wblk(sc.get("title", ""), 0.0, 0.25)}</div>')
        body = (f'<div class="evidence{" topbar-mode" if topbar else ""}">{header}'
                f'<div class="frame surf pg" data-kind="clipx" data-start="0.04" data-end="0.42">'
                f'<div class="chrome"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span>'
                f'<span class="tag">{_fmt(tag)}</span></div>'
                f'<div class="shot-wrap"><img class="shot pg" data-kind="pan" data-start="0.1" data-end="0.95" '
                f'data-dist="{sc.get("pan", 160)}" src="{img_src}"></div></div>'
                f'<div class="note rv" data-frac="0.3">{_fmt(sc.get("note", ""))}</div>')
        restlist = sc.get("restlist")
        if restlist and topbar:
            # 화면 캡처만으론 다 안 보이는 나머지 항목을 같은 실측 숫자로 큼직하게 이어서 — 좌우 트리밍 금지 피드백 이후 패턴
            from PIL import Image as _PILImage
            ip = Path(sc["image"]) if Path(sc["image"]).is_absolute() else ROOT / sc["image"]
            iw, ih = _PILImage.open(ip).size
            content_w = W - 50 - 220
            frame_h = round(content_w * ih / iw) + 50
            rl_top = 250 + frame_h + 26
            rows = "".join(
                f'<div class="rl-row pg" data-kind="pop" data-start="{0.55 + i * 0.05:.3f}" data-end="{0.55 + i * 0.05 + 0.08:.3f}">'
                f'<span class="rk">{_fmt(r["rank"])}</span><span class="nm">{_fmt(r["name"])}</span><span class="tk">{_fmt(r["value"])}</span></div>'
                for i, r in enumerate(restlist))
            body += (f'<div class="restlist" style="top:{rl_top}px">'
                     f'<div class="rl-lbl rv" data-frac="0.5">{_fmt(sc.get("restlist_label", "이어서 보면"))}</div>{rows}</div>')
        body += "</div>"
    elif t == "hook":
        v = sc.get("visual")
        spec = sc.get("specsheet")
        chips = sc.get("chips")
        if spec:
            # 순위 행이 위에서부터 하나씩 "탁탁" 팝인(unfurl) — 2026-10-20 탐님 요청
            rows = "".join(
                f'<div class="sp pg" data-kind="pop" data-start="{0.015 * i:.3f}" data-end="{0.015 * i + 0.05:.3f}">'
                f'<span class="k">{_fmt(r["k"])}</span><span class="v">{_fmt(r["v"])}</span></div>'
                for i, r in enumerate(spec))
            specbg = f'<div class="specbg rv" data-frac="0"><div class="lbl">{_fmt(sc.get("spec_label", "실측 데이터"))}</div>{rows}</div>'
            if chips:
                n = len(chips)
                chip_divs = "".join(
                    f'<div class="chip pg" data-kind="pop" data-start="{0.5 + i * 0.07:.3f}" data-end="{0.5 + i * 0.07 + 0.06:.3f}" '
                    f'data-hs="{0.58 + i * 0.07:.3f}" data-he="{0.58 + i * 0.07 + 0.18:.3f}" id="chip{i}">'
                    f'<div class="cv">{_fmt(c["value"])}</div><div class="cl">{_fmt(c.get("label", ""))}</div></div>'
                    for i, c in enumerate(chips))
                connect = sc.get("connect")
                connline = ""
                if connect and len(connect) == 2 and n >= 2:
                    # 퍼센트 좌표 계산 대신 실제 칩 DOM 위치를 JS에서 읽어 선을 긋는다(그리드 추정 오차 방지)
                    connline = (f'<svg class="connectline" style="position:absolute;inset:0;overflow:visible" pointer-events="none">'
                                f'<path class="connline" data-s="0.78" data-from="chip{connect[0]}" data-to="chip{connect[1]}" '
                                f'fill="none" stroke="var(--accent2)" stroke-width="3" stroke-linecap="round" stroke-dasharray="9 7"/></svg>')
                chipgrid = f'<div class="chips">{connline}{chip_divs}</div>'
            else:
                chipgrid = ""
            fg = ('<div class="fgmask">' + f'<div class="t">{_wblk(sc["text"], 0.02, 0.5 if (v or chips) else 1.0)}</div>'
                  + (_visual(v, 0.5, 0.95) if v else "") + chipgrid + "</div>")
            body = f'<div class="hook has-v has-spec">{specbg}{fg}</div>'
        elif v:
            body = (f'<div class="hook has-v"><div class="t">{_wblk(sc["text"], 0.02, 0.5)}</div>'
                    + _visual(v, 0.5, 0.95) + '</div>')
        else:
            body = f'<div class="hook"><div class="t">{_wblk(sc["text"], 0.02, 1.0)}</div></div>'
    elif t == "mockup":
        kic_end = 0.22
        path_at = kic_end + 0.03
        lines = sc["text_lines"]
        wtot = sum(len(x) for x in lines) or 1
        s = kic_end + 0.14
        body = f'<div class="mockup"><div class="kicker">{_wblk(sc["kicker"], 0.02, kic_end)}</div>'
        body += (f'<div class="win"><div class="box rv surf" data-at="0">'
                f'<div class="path rv" data-frac="{path_at:.3f}"><span class="dot r"></span><span class="dot y"></span>'
                f'<span class="dot g"></span><span class="ptxt">{_fmt(sc["path"])}</span></div>'
                f'<div class="body"><div class="plabel rv" data-frac="{path_at + 0.1:.3f}">{_fmt(sc["prompt_label"])}</div>'
                f'<div class="field">')
        for li, line in enumerate(lines):
            frac = len(line) / wtot
            e = min(0.97, s + frac * (0.97 - (kic_end + 0.14)))
            nxt = min(0.99, e + 0.03) if li < len(lines) - 1 else 0.99
            body += f'{_wblk(line, s, e)}<span class="cursor" data-from="{s:.3f}" data-to="{nxt:.3f}"></span>'
            if li < len(lines) - 1:
                body += "<br>"
            s = e
        body += f'</div></div></div></div><div class="foot rv" data-frac="0.99">{_fmt(sc.get("foot", ""))}</div></div>'
    elif t == "proof":
        b, a = sc["before"], sc["after"]
        vmax = max(_numval(b["value"]), _numval(a["value"])) or 1
        b_pct = b.get("pct", round(_numval(b["value"]) / vmax * 100))
        a_pct = a.get("pct", round(_numval(a["value"]) / vmax * 100))
        body = (f'<div class="proof"><div class="headline">{_wblk(sc["headline"], 0.02, 0.8)}</div>'
                f'<div class="mid"><div class="panel surf rv" data-at="0">'
                f'<div class="row rv" data-frac="0.25"><div class="lv"><span>{_fmt(b["label"])}</span>'
                f'<b class="pg" data-kind="count" data-target="{b["value"]}" data-start="0.3" data-end="0.55">0</b></div>'
                f'<div class="track"><div class="fill pg" data-kind="bar" data-pct="{b_pct}" data-start="0.3" data-end="0.55"></div></div></div>'
                f'<div class="row after rv" data-frac="0.55"><div class="lv"><span>{_fmt(a["label"])}</span>'
                f'<b class="pg" data-kind="count" data-target="{a["value"]}" data-start="0.6" data-end="0.92">0</b></div>'
                f'<div class="track"><div class="fill pg" data-kind="bar" data-pct="{a_pct}" data-start="0.6" data-end="0.92"></div></div></div>'
                f'<div class="note rv" data-frac="0.95">{_fmt(sc.get("note", ""))}</div></div></div>'
                f'<div class="foot rv" data-frac="1.0">{_fmt(sc.get("foot", ""))}</div></div>')
    elif t == "flow":
        steps = sc["steps"]; n = len(steps)
        wtot = sum(len(st["label"]) for st in steps) or 1
        gap, top0 = 56, 260
        cards, arrows, y, s = [], [], top0, 0.18
        for i, st in enumerate(steps):
            h = 150 if st.get("sub") else 86
            frac = len(st["label"]) / wtot
            e = min(0.9, s + frac * (0.95 - 0.18))
            cls = "card hi surf pg" if st.get("hi") else "card surf pg"
            label = _fmt(st["label"]) + (f'<span class="sub">{_fmt(st["sub"])}</span>' if st.get("sub") else "")
            w = st.get("w", 320)
            cards.append(f'<div class="{cls}" data-kind="pop" data-start="{s:.3f}" data-end="{s + 0.01:.3f}" '
                        f'style="left:{540 - w // 2}px;top:{y}px;width:{w}px;height:{h}px">{label}</div>')
            if i < n - 1:
                ay = y + h
                a_end = e
                a_start = max(s, a_end - 0.08)
                arrows.append(f'<svg class="pg" data-kind="stroke" data-len="54" data-start="{a_start:.3f}" data-end="{a_end:.3f}" '
                             f'width="12" height="60" viewBox="0 0 12 60" style="position:absolute;left:534px;top:{ay}px;overflow:visible;'
                             f'fill:none;stroke:#3a4252;stroke-width:3;stroke-dasharray:54;stroke-dashoffset:54">'
                             f'<defs><marker id="fh{i}" orient="auto" markerWidth="7" markerHeight="7" refX="3" refY="3">'
                             f'<path d="M0 0 L6 3 L0 6 Z" fill="#3a4252"/></marker></defs>'
                             f'<path d="M 6 0 L 6 54" marker-end="url(#fh{i})"/></svg>')
            y += h + gap; s = e
        body = (f'<div class="flow"><div class="kicker rv" data-frac="0">{_fmt(sc.get("kicker", ""))}</div>'
                f'<div class="title">{_wblk(sc["title"], 0.0, 0.15)}</div>' + "".join(arrows) + "".join(cards)
                + f'<div class="foot rv" data-frac="0.96">{_fmt(sc.get("foot", ""))}</div></div>')
    elif t == "memo":
        if theme == "ai":
            palette = ["#FF7A92", "#B59CFF", "#8FC1FF", "#7BE8AE", "#FFC168"]
            rows = []
            for i, it in enumerate(sc["items"]):
                name = re.sub(r":[a-z_]+:", "", it["name"]).strip()
                lines = "".join(f'<div class="rl"><span class="dot"></span>{_fmt(x)}</div>' for x in it.get("lines", []))
                rows.append(f'<div class="row rv" data-frac="{0.15 + i * 0.22:.3f}" style="--rc:{palette[i % len(palette)]}">'
                            f'<div class="rnum-wrap"><div class="num">{i + 1:02d}</div></div>'
                            f'<div style="flex:1"><div class="rt">{_fmt(name)}</div>{lines}</div></div>')
            body = (f'<div class="memo rv" data-at="0">'
                    f'<div class="mhead"><div class="dot-logo"></div><div class="mlbl">AT A GLANCE</div></div>'
                    f'<div class="mtt">{_fmt(sc["title"])}</div>' + "".join(rows)
                    + f'<div class="ft rv" data-frac="{0.15 + len(sc["items"]) * 0.22 + 0.1:.3f}">{_fmt(sc.get("foot", ""))}</div></div>')
        else:
            items = "".join(
                f'<div class="it rv" data-frac="{0.15 + i * 0.22:.3f}"><div class="nm">{_fmt(it["name"])}</div>'
                + "".join(f'<div class="ln">{_fmt(x)}</div>' for x in it.get("lines", [])) + "</div>"
                for i, it in enumerate(sc["items"]))
            body = (f'<div class="memo rv" data-at="0">'
                    f'<div class="tt">{_fmt(sc["title"])}</div>{items}'
                    f'<div class="ft rv" data-frac="{0.15 + len(sc["items"]) * 0.22 + 0.1:.3f}">{_fmt(sc.get("foot", ""))}</div></div>')
    else:
        raise ValueError(f"모르는 장면 종류: {t}")
    srcnote = f'<div class="srcnote rv" data-frac="0.08">{_fmt(sc["source"])}</div>' if sc.get("source") else ""
    # 짧은 컷 자막(2026-10-20 확정) — 볼드 없이, 문장 전체가 아니라 짧은 구 단위, 장면마다 같은 고정 위치
    cap = sc.get("cap")
    cap_html = f'<div class="cap2"><span class="rv" data-frac="0">{_fmt(cap)}</span></div>' if cap else ""
    if theme == "ai":
        sparks = "".join(
            f'<span class="spark" style="width:{3 + i % 3 * 2}px;height:{3 + i % 3 * 2}px" '
            f'data-ang="{i * 60 + 18}" data-r="{76 + (i % 3) * 18}" data-speed="{0.55 + (i % 4) * 0.13:.2f}" '
            f'data-phase="{i * 1.13:.2f}"></span>'
            for i in range(6))
        if topbar:
            # 2026-10-20 틱톡 UI 분석 후 기본 레이아웃 확정: 아바타 우측 상단, 우측 150px·하단 250px 비움
            corner = (f'<div class="topbar2"><div class="kicker2 rv" data-frac="0">{_fmt(topbar.get("kicker", ""))}</div>'
                      f'<div class="title2">{_wblk(topbar.get("title", ""), 0.0, 0.2)}</div></div>'
                      f'<div class="avatarGroupTop"><div class="picwrap">'
                      f'<div class="glow"></div>'
                      f'<div class="pic"><img src="{_img(AVATAR["open"])}"></div>'
                      f'<svg class="ringhl" viewBox="0 0 154 154"><circle cx="77" cy="77" r="71" fill="none" '
                      f'stroke="var(--accent2)" stroke-width="3" stroke-linecap="round" stroke-dasharray="55 390"/></svg>'
                      f'{sparks}</div><div class="logo">BBAI</div></div>')
        else:
            corner = (f'<div class="avatarGroup"><div class="logo">BBAI</div>'
                      f'<div class="picwrap">'
                      f'<div class="glow"></div>'
                      f'<div class="pic"><img src="{_img(AVATAR["open"])}"></div>'
                      f'<svg class="ringhl" viewBox="0 0 196 196"><circle cx="98" cy="98" r="90" fill="none" '
                      f'stroke="var(--accent2)" stroke-width="3" stroke-linecap="round" stroke-dasharray="70 495"/></svg>'
                      f'{sparks}'
                      f'</div></div>')
    else:
        corner = f'<div class="badge rv" data-frac="0.1">{badge_txt}</div>'
    js = JS.replace("%SPEECH%", f"{max(speech, 0.01):.3f}").replace("%VOICEENV%", json.dumps(voice_env or []))
    theme_css = _theme_css(theme)
    blobs = _blobs(theme)
    return (f"<html><head><meta charset='utf-8'><style>{theme_css}{CSS}</style></head>"
            f"<body class='theme-{theme}'>{blobs}{body}{srcnote}{cap_html}"
            f'{corner}<script>{js}</script></body></html>')


def render(spec_path: str) -> Path:
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    name = Path(spec_path).stem + "-scene"
    work = OUT / name
    work.mkdir(parents=True, exist_ok=True)
    ch = spec.get("ch", "ai")
    brand = BRAND.get(ch, BRAND["ai"])
    voice = VOICE_CHAR if ch == "ai" else VOICE   # 실전편 캐릭터는 전용 목소리(nara), 크루는 기존 그대로
    scenes = spec["scenes"]

    durs = []
    for i, sc in enumerate(scenes):
        text = re.sub(r":[a-z_]+:", "", sc.get("narration", "")).replace("**", "").strip()
        raw = work / f"s{i}.voice.mp3"
        if not text:
            raw = work / f"s{i}.silent.wav"
            _run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=mono", "-t", "0.05", str(raw)])
            speech = 0.0
        else:
            if not _clova(text, voice["speaker"], voice["speed"], raw):
                raise RuntimeError("클로바 키 없음 — .env 확인")
            trim = work / f"s{i}.voice.wav"
            _run(["ffmpeg", "-y", "-i", str(raw), "-af", "silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
                  "silenceremove=start_periods=1:start_threshold=-50dB,areverse", str(trim)])
            raw = trim
            speech = float(_run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(raw)]))
        hold_min = sc.get("hold", 0.0)
        dur = max(speech + TAIL, hold_min if not text else speech + TAIL)
        env = _voice_envelope(raw, speech if speech > 0 else dur) if ch == "ai" else None
        durs.append((raw, speech, dur, env))

    from playwright.sync_api import sync_playwright
    parts = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        for i, sc in enumerate(scenes):
            raw, speech, dur, env = durs[i]
            pg.set_content(_page(sc, brand, speech if speech > 0 else dur, env))
            seg = work / f"s{i}.mp4"
            enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                                    "-i", str(raw), "-c:v", "libx264", "-preset", "slow", "-crf", "16",
                                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", str(seg)],
                                   stdin=subprocess.PIPE)
            for k in range(int(dur * FPS) + 1):
                pg.evaluate(f"render({k / FPS})")
                enc.stdin.write(pg.screenshot(type="jpeg", quality=92))
            enc.stdin.close()
            if enc.wait() != 0:
                raise RuntimeError(f"장면 {i} 인코딩 실패")
            parts.append(seg)
        b.close()

    lst = work / "list.txt"
    lst.write_text("".join(f"file '{q.name}'\n" for q in parts), encoding="utf-8")
    final = OUT / f"{name}.mp4"
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "copy",
          "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k", "-ar", str(SR), str(final)])
    return final
