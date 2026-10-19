"""씬 스타일 숏폼 — 주 1회 "실전편" 전용 포맷.

메인 포맷(shorts_anim)과 다른 점: 로봇이 연기하지 않고 구석 워터마크로만 남고,
한 장면에 하나의 사실만, 글자는 훨씬 크게, 실제 화면을 흉내 낸 목업으로 보여 준다.
ai__scene류 계정을 참고해 2026-10-19 탐님과 함께 정한 포맷 (스틸 4종 비교 후 확정).

장면 종류
  hook   — 큰 글자 한 덩어리만 (text, narration)
  mockup — 앱 화면 목업 (kicker, path, prompt_label, text_lines[], foot, narration)
  proof  — 막대그래프로 비교 (headline, before{label,value,pct}, after{...}, note, foot, narration)
  flow   — 화살표로 이어진 단계 (kicker, title, steps[], foot, narration) — 여러 단계짜리 소재에만
  memo   — 말 없는 마지막 총정리 카드 (shorts_anim과 같은 형태: title, items[{name,lines[]}], foot, hold)

사용: python -m radar scene briefs/shorts/파일.json → out/shorts/파일-scene.mp4
"""
import json
import re
import subprocess
from pathlib import Path

from .shorts import OUT, ROOT, W, H, _run
from .shorts_anim import SR, VOICE, _clova, _fmt, _icon

FPS = 30
TAIL = 0.45          # 말 끝나고 다음 장면까지 여백(초) — 메인보다 더 타이트
BRAND = {"ai": ("삐빅 AI", "@bbibik_ai"), "crew": ("삐빅 크루", "@bbibik_crew")}

CSS = """
*{box-sizing:border-box;margin:0}
body{width:1080px;height:1920px;background:#12151c;color:#f4f6f8;overflow:hidden;position:relative;
 font-family:"Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all}
.ic{height:1.1em;width:auto;vertical-align:-0.22em;margin-right:.14em;border-radius:.2em}
mark.hl{background:none;color:#ffd166}
.badge{position:absolute;right:52px;bottom:80px;width:64px;height:64px;border-radius:18px;background:#1c2330;
 border:1px solid #2a3647;display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:800;
 color:#5ae0ff;opacity:0}

/* hook */
.hook{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;align-items:center;padding:0 90px}
.hook .t{font-size:104px;font-weight:800;line-height:1.3;letter-spacing:-.01em;opacity:0;transform:translateY(16px)}

/* mockup */
.mockup{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;flex-direction:column;padding-bottom:210px}
.mockup .kicker{padding:84px 80px 0;font-size:58px;font-weight:800;line-height:1.35;opacity:0;transform:translateY(12px)}
.mockup .win{flex:1;display:flex;align-items:center;padding:60px 66px 0}
.mockup .win .box{width:100%;border-radius:32px;background:#0d1016;border:1px solid #232b38;overflow:hidden;opacity:0;transform:translateY(16px)}
.mockup .win .path{padding:26px 38px;border-bottom:1px solid #1c2330;font-size:30px;color:#5f6b7a}
.mockup .win .body{padding:40px 38px 44px}
.mockup .win .plabel{font-size:28px;color:#5f6b7a;margin-bottom:18px}
.mockup .win .field{border:1px solid #2a3647;border-radius:22px;padding:32px;font-size:36px;line-height:1.75;color:#e7ecf2;background:#10151e}
.mockup .foot{padding:50px 80px 0;font-size:32px;color:#9aa6b6;opacity:0}

/* proof */
.proof{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;flex-direction:column;padding-bottom:210px}
.proof .headline{padding:84px 80px 0;font-size:70px;font-weight:800;line-height:1.3;opacity:0;transform:translateY(12px)}
.proof .bars{flex:1;display:flex;flex-direction:column;justify-content:center;padding:70px 80px 0;gap:52px}
.proof .row{display:flex;flex-direction:column;gap:18px;opacity:0;transform:translateY(10px)}
.proof .row .lv{display:flex;justify-content:space-between;font-size:32px;color:#9aa6b6}
.proof .row .lv b{color:#e7ecf2;font-size:34px}
.proof .row.after .lv b{color:#ffd166;font-weight:800}
.proof .track{height:34px;border-radius:17px;background:#1c2330;overflow:hidden}
.proof .fill{height:100%;background:#3a4252;width:0}
.proof .row.after .fill{background:#ffd166}
.proof .note{padding:0 80px;font-size:30px;color:#6b7c8f;opacity:0}
.proof .foot{padding:36px 80px 0;font-size:32px;color:#9aa6b6;opacity:0}

/* flow */
.flow{position:absolute;left:0;right:0;top:0;bottom:0}
.flow .kicker{position:absolute;left:80px;top:72px;font-size:28px;font-weight:800;letter-spacing:.04em;color:#ffd166;opacity:0}
.flow .title{position:absolute;left:80px;top:118px;width:640px;font-size:58px;font-weight:800;line-height:1.3;opacity:0;transform:translateY(10px)}
.flow .card{position:absolute;box-sizing:border-box;display:flex;align-items:center;justify-content:center;text-align:center;
 border-radius:26px;background:#1c2330;border:1px solid #2a3647;color:#e7ecf2;font-size:32px;font-weight:700;padding:16px;opacity:0;transform:translateY(10px)}
.flow .card.hi{background:#1c1510;border-color:#ffd166;color:#ffd166;font-weight:800}
.flow .sub{display:block;font-size:24px;font-weight:500;color:#9aa6b6;margin-top:6px}
.flow .foot{position:absolute;left:80px;right:80px;bottom:150px;font-size:32px;color:#9aa6b6;opacity:0}

/* memo — 말 없는 마지막 총정리 (shorts_anim과 같은 느낌의 종이색 카드) */
.memo{position:absolute;left:66px;right:66px;top:170px;bottom:150px;background:#fbf7f0;border-radius:40px;
 padding:64px 58px 50px;box-shadow:0 18px 50px rgba(0,0,0,.45);display:flex;flex-direction:column;gap:30px;overflow:hidden;opacity:0}
.memo .tt{font-size:64px;font-weight:900;color:#1f1b14;line-height:1.18;border-bottom:5px dashed #d9cfb5;padding-bottom:22px}
.memo .it{border-left:9px solid #f0b400;padding:4px 0 4px 28px}
.memo .nm{font-size:40px;font-weight:900;color:#1f1b14;line-height:1.3}
.memo .nm .ic{height:1.35em;vertical-align:-0.36em;margin-right:.24em}
.memo .ln{font-size:28px;color:#5d5545;font-weight:600;line-height:1.42;margin-top:4px}
.memo .ft{font-size:26px;color:#7a7060;margin-top:auto}
"""

JS = r"""(() => {
const SC = %SCENE%;
const ease = x => 1 - Math.pow(1 - Math.min(Math.max(x, 0), 1), 3);
window.render = (t) => {
  const p = ease(t / 0.4);
  document.querySelectorAll('.rv').forEach(el => { el.style.opacity = p; el.style.transform = 'translateY(' + (1 - p) * 14 + 'px)'; });
  const badge = document.querySelector('.badge'); if (badge) badge.style.opacity = ease((t - 0.1) / 0.3);
  if (SC.type === 'proof') {
    const q = ease((t - 0.3) / 0.6);
    document.querySelectorAll('.proof .fill').forEach(el => { el.style.width = (parseFloat(el.dataset.pct) * Math.min(1, Math.max(0, q))) + '%'; });
  }
};
})();"""


def _page(sc: dict, brand: tuple) -> str:
    t = sc["type"]
    badge_txt = "AI" if brand[1].endswith("ai") else "크루"
    if t == "hook":
        body = f'<div class="hook"><div class="t rv">{_fmt(sc["text"])}</div></div>'
    elif t == "mockup":
        lines = "<br>".join(_fmt(x) for x in sc["text_lines"])
        body = (f'<div class="mockup"><div class="kicker rv">{_fmt(sc["kicker"])}</div>'
                f'<div class="win"><div class="box rv"><div class="path">{_fmt(sc["path"])}</div>'
                f'<div class="body"><div class="plabel">{_fmt(sc["prompt_label"])}</div>'
                f'<div class="field">{lines}</div></div></div></div>'
                f'<div class="foot rv">{_fmt(sc.get("foot", ""))}</div></div>')
    elif t == "proof":
        b, a = sc["before"], sc["after"]
        body = (f'<div class="proof"><div class="headline rv">{_fmt(sc["headline"])}</div>'
                f'<div class="bars">'
                f'<div class="row rv"><div class="lv"><span>{_fmt(b["label"])}</span><b>{_fmt(b["value"])}</b></div>'
                f'<div class="track"><div class="fill" data-pct="{b.get("pct", 100)}"></div></div></div>'
                f'<div class="row after rv"><div class="lv"><span>{_fmt(a["label"])}</span><b>{_fmt(a["value"])}</b></div>'
                f'<div class="track"><div class="fill" data-pct="{a.get("pct", 100)}"></div></div></div>'
                f'<div class="note rv">{_fmt(sc.get("note", ""))}</div></div>'
                f'<div class="foot rv">{_fmt(sc.get("foot", ""))}</div></div>')
    elif t == "flow":
        n = len(sc["steps"])
        gap, top0 = 56, 260
        hh = {3: 86, 2: 120}.get(1, 86)      # 기본 카드 높이(한 줄)
        cards, arrows, y = [], [], top0
        for i, st in enumerate(sc["steps"]):
            h = 150 if st.get("sub") else 86
            cls = "card hi rv" if st.get("hi") else "card rv"
            label = _fmt(st["label"]) + (f'<span class="sub">{_fmt(st["sub"])}</span>' if st.get("sub") else "")
            cards.append(f'<div class="{cls}" style="left:{540 - st.get("w", 320) // 2}px;top:{y}px;width:{st.get("w", 320)}px;height:{h}px">{label}</div>')
            if i < n - 1:
                ay = y + h
                arrows.append(f'<svg width="12" height="60" viewBox="0 0 12 60" style="position:absolute;left:534px;top:{ay}px;overflow:visible;fill:none;stroke:#3a4252;stroke-width:3" ><defs><marker id="fh{i}" orient="auto" markerWidth="7" markerHeight="7" refX="3" refY="3"><path d="M0 0 L6 3 L0 6 Z" fill="#3a4252"/></marker></defs><path d="M 6 0 L 6 54" marker-end="url(#fh{i})"/></svg>')
            y += h + gap
        body = (f'<div class="flow"><div class="kicker rv">{_fmt(sc.get("kicker", ""))}</div>'
                f'<div class="title rv">{_fmt(sc["title"])}</div>' + "".join(arrows) + "".join(cards)
                + f'<div class="foot rv">{_fmt(sc.get("foot", ""))}</div></div>')
    elif t == "memo":
        items = "".join(f'<div class="it rv"><div class="nm">{_fmt(it["name"])}</div>'
                        + "".join(f'<div class="ln">{_fmt(x)}</div>' for x in it.get("lines", [])) + "</div>"
                        for it in sc["items"])
        body = (f'<div class="memo rv"><div class="tt">{_fmt(sc["title"])}</div>{items}'
                f'<div class="ft">{_fmt(sc.get("foot", ""))}</div></div>')
    else:
        raise ValueError(f"모르는 장면 종류: {t}")
    js = JS.replace("%SCENE%", json.dumps({"type": t}))
    return (f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}"
            f'<div class="badge">{badge_txt}</div><script>{js}</script></body></html>')


def render(spec_path: str) -> Path:
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    name = Path(spec_path).stem + "-scene"
    work = OUT / name
    work.mkdir(parents=True, exist_ok=True)
    brand = BRAND.get(spec.get("ch", "ai"), BRAND["ai"])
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
            if not _clova(text, VOICE["speaker"], VOICE["speed"], raw):
                raise RuntimeError("클로바 키 없음 — .env 확인")
            trim = work / f"s{i}.voice.wav"
            _run(["ffmpeg", "-y", "-i", str(raw), "-af", "silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
                  "silenceremove=start_periods=1:start_threshold=-50dB,areverse", str(trim)])
            raw = trim
            speech = float(_run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(raw)]))
        dur = max(speech + TAIL, sc.get("hold", 0.0))
        durs.append((raw, speech, dur))

    from playwright.sync_api import sync_playwright
    parts = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        for i, sc in enumerate(scenes):
            raw, speech, dur = durs[i]
            pg.set_content(_page(sc, brand))
            seg = work / f"s{i}.mp4"
            enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                                    "-i", str(raw), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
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
