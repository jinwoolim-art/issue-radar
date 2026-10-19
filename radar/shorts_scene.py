"""씬 스타일 숏폼 — 주 1회 "실전편" 전용 포맷.

메인 포맷(shorts_anim)과 다른 점: 로봇이 연기하지 않고 구석 워터마크로만 남고,
한 장면에 하나의 사실만, 글자는 훨씬 크게, 실제 화면을 흉내 낸 목업으로 보여 준다.
모든 움직임은 **멘트(내레이션)에 맞춰** 터진다 — 그림만 봐도, 소리만 들어도 내용이 전달되게.
ai__scene류 계정을 참고해 2026-10-19 탐님과 함께 정한 포맷.

애니메이션 두 가지 기본 틀
  "단어 팝인"  — 글자 뭉치를 단어 단위로 나눠, 말하는 순간 통통 튀며 나타남 (훅 제목, 목업 타이핑, 흐름도 제목)
  "진행 애니메이션" — 막대가 차오르고, 숫자가 세어 올라가고, 화살표가 그어짐 (증거의 막대그래프, 흐름도의 화살표)
둘 다 장면표에 시간을 직접 적지 않는다 — 글자 수 비율로 멘트 길이 안에 자동 배분한다 (shorts_anim의 자막 타이밍과 같은 방식).

장면 종류
  hook   — 큰 글자 한 덩어리, 단어 팝인 (text, narration)
  mockup — 앱 화면 목업, 키커는 단어 팝인 + 줄마다 타이핑 (kicker, path, prompt_label, text_lines[], foot, narration)
  proof  — 막대그래프 전/후 비교 (headline, before{label,value}, after{label,value}, note, foot, narration)
           ⚠️ value는 숫자로 끝나야 카운트업됨(예 "1,500자"). 꾸며낸 통계 금지 — 출처로 확인된 숫자만.
  flow   — 화살표로 이어진 단계, 카드가 순서대로 통통 튀며 등장 + 화살표가 그어짐
           (kicker, title, steps[{label,sub?,hi?,w?}], foot, narration) — 여러 단계짜리 소재에만
  memo   — 말 없는 마지막 총정리 카드 (항목이 순서대로 올라옴, shorts_anim과 같은 형태)

사용: python -m radar scene briefs/shorts/파일.json → out/shorts/파일-scene.mp4
"""
import json
import re
import subprocess
from pathlib import Path

from .shorts import OUT, ROOT, W, H, _run
from .shorts_anim import SR, VOICE, _clova, _fmt, _icon

FPS = 30
TAIL = 0.45
BRAND = {"ai": ("삐빅 AI", "@bbibik_ai"), "crew": ("삐빅 크루", "@bbibik_crew")}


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


CSS = """
*{box-sizing:border-box;margin:0}
body{width:1080px;height:1920px;background:#12151c;color:#f4f6f8;overflow:hidden;position:relative;
 font-family:"Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all}
.ic{height:1.1em;width:auto;vertical-align:-0.22em;margin-right:.14em;border-radius:.2em}
.wd{display:inline-block;opacity:0}
.wd.hl{color:#ffd166}
.badge{position:absolute;right:52px;bottom:80px;width:64px;height:64px;border-radius:18px;background:#1c2330;
 border:1px solid #2a3647;display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:800;
 color:#5ae0ff;opacity:0}

/* hook */
.hook{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;align-items:center;padding:0 90px}
.hook .t{font-size:104px;font-weight:800;line-height:1.3;letter-spacing:-.01em}

/* mockup */
.mockup{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;flex-direction:column;padding-bottom:210px}
.mockup .kicker{padding:84px 80px 0;font-size:58px;font-weight:800;line-height:1.35}
.mockup .win{flex:1;display:flex;align-items:center;padding:60px 66px 0}
.mockup .win .box{width:100%;border-radius:32px;background:#0d1016;border:1px solid #232b38;overflow:hidden;opacity:0;transform:translateY(16px) scale(.97)}
.mockup .win .path{padding:26px 38px;border-bottom:1px solid #1c2330;font-size:30px;color:#5f6b7a;opacity:0}
.mockup .win .path.on{color:#9fb0c3}
.mockup .win .body{padding:40px 38px 44px}
.mockup .win .plabel{font-size:28px;color:#5f6b7a;margin-bottom:18px;opacity:0}
.mockup .win .field{border:1px solid #2a3647;border-radius:22px;padding:32px;font-size:36px;line-height:1.75;color:#e7ecf2;background:#10151e}
.mockup .cursor{display:inline-block;width:4px;height:36px;background:#ffd166;vertical-align:-7px;margin-left:3px;opacity:0}
.mockup .foot{padding:50px 80px 0;font-size:32px;color:#9aa6b6;opacity:0}

/* proof */
.proof{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;flex-direction:column;padding-bottom:210px}
.proof .headline{padding:84px 80px 0;font-size:70px;font-weight:800;line-height:1.3}
.proof .bars{flex:1;display:flex;flex-direction:column;justify-content:center;padding:70px 80px 0;gap:52px}
.proof .row{display:flex;flex-direction:column;gap:18px;opacity:0;transform:translateY(10px)}
.proof .row .lv{display:flex;justify-content:space-between;font-size:32px;color:#9aa6b6}
.proof .row .lv b{color:#e7ecf2;font-size:34px;font-variant-numeric:tabular-nums}
.proof .row.after .lv b{color:#ffd166;font-weight:800}
.proof .track{height:34px;border-radius:17px;background:#1c2330;overflow:hidden}
.proof .fill{height:100%;background:#3a4252;width:0%}
.proof .row.after .fill{background:#ffd166;box-shadow:0 0 0 0 rgba(255,209,102,.5)}
.proof .note{padding:0 80px;font-size:30px;color:#6b7c8f;opacity:0}
.proof .foot{padding:36px 80px 0;font-size:32px;color:#9aa6b6;opacity:0}

/* flow */
.flow{position:absolute;left:0;right:0;top:0;bottom:0}
.flow .kicker{position:absolute;left:80px;top:72px;font-size:28px;font-weight:800;letter-spacing:.04em;color:#ffd166;opacity:0}
.flow .title{position:absolute;left:80px;top:118px;width:640px;font-size:58px;font-weight:800;line-height:1.3}
.flow .card{position:absolute;box-sizing:border-box;display:flex;align-items:center;justify-content:center;text-align:center;
 border-radius:26px;background:#1c2330;border:1px solid #2a3647;color:#e7ecf2;font-size:32px;font-weight:700;padding:16px;
 opacity:0;transform:scale(.75)}
.flow .card.hi{background:#1c1510;border-color:#ffd166;color:#ffd166;font-weight:800}
.flow .sub{display:block;font-size:24px;font-weight:500;color:#9aa6b6;margin-top:6px}
.flow .foot{position:absolute;left:80px;right:80px;bottom:150px;font-size:32px;color:#9aa6b6;opacity:0}

/* memo */
.memo{position:absolute;left:66px;right:66px;top:170px;bottom:150px;background:#fbf7f0;border-radius:40px;
 padding:64px 58px 50px;box-shadow:0 18px 50px rgba(0,0,0,.45);display:flex;flex-direction:column;gap:30px;overflow:hidden;opacity:0}
.memo .tt{font-size:64px;font-weight:900;color:#1f1b14;line-height:1.18;border-bottom:5px dashed #d9cfb5;padding-bottom:22px}
.memo .it{border-left:9px solid #f0b400;padding:4px 0 4px 28px;opacity:0;transform:translateY(14px)}
.memo .nm{font-size:40px;font-weight:900;color:#1f1b14;line-height:1.3}
.memo .nm .ic{height:1.35em;vertical-align:-0.36em;margin-right:.24em}
.memo .ln{font-size:28px;color:#5d5545;font-weight:600;line-height:1.42;margin-top:4px}
.memo .ft{font-size:26px;color:#7a7060;margin-top:auto;opacity:0}
"""

JS = r"""(() => {
const SPEECH = %SPEECH%;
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
    if (kind === 'bar') el.style.width = (Math.max(0, Math.min(1.08, p)) * 100) + '%';
    else if (kind === 'count') el.textContent = fmtNum(el.dataset.target, Math.max(0, Math.min(1, p)));
    else if (kind === 'stroke') { const len = parseFloat(el.dataset.len); el.style.strokeDashoffset = len * (1 - Math.max(0, Math.min(1, easeOut((t - s) / Math.max(0.05, e - s))))); }
    else if (kind === 'pop') { const q = Math.max(0, Math.min(1, p)); el.style.opacity = t > s ? 1 : 0; el.style.transform = `scale(${0.75 + 0.25 * q})`; }
  });
  document.querySelectorAll('.cursor').forEach(c => {
    const on = t >= parseFloat(c.dataset.from) && t < parseFloat(c.dataset.to);
    c.style.opacity = on ? (Math.floor(t * 2.6) % 2 ? 1 : 0.15) : 0;
  });
};
})();"""


def _page(sc: dict, brand: tuple, speech: float) -> str:
    t = sc["type"]
    badge_txt = "AI" if brand[1].endswith("ai") else "크루"
    if t == "hook":
        body = f'<div class="hook"><div class="t">{_wblk(sc["text"], 0.02, 1.0)}</div></div>'
    elif t == "mockup":
        kic_end = 0.22
        path_at = kic_end + 0.03
        lines = sc["text_lines"]
        wtot = sum(len(x) for x in lines) or 1
        s = kic_end + 0.14
        body = f'<div class="mockup"><div class="kicker">{_wblk(sc["kicker"], 0.02, kic_end)}</div>'
        body += (f'<div class="win"><div class="box rv" data-at="0">'
                f'<div class="path rv" data-frac="{path_at:.3f}">{_fmt(sc["path"])}</div>'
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
        body = (f'<div class="proof"><div class="headline">{_wblk(sc["headline"], 0.02, 0.85)}</div>'
                f'<div class="bars">'
                f'<div class="row rv" data-frac="0.25"><div class="lv"><span>{_fmt(b["label"])}</span>'
                f'<b class="pg" data-kind="count" data-target="{b["value"]}" data-start="0.3" data-end="0.55">0</b></div>'
                f'<div class="track"><div class="fill pg" data-kind="bar" data-start="0.3" data-end="0.55"></div></div></div>'
                f'<div class="row after rv" data-frac="0.55"><div class="lv"><span>{_fmt(a["label"])}</span>'
                f'<b class="pg" data-kind="count" data-target="{a["value"]}" data-start="0.6" data-end="0.92">0</b></div>'
                f'<div class="track"><div class="fill pg" data-kind="bar" data-start="0.6" data-end="0.92"></div></div></div>'
                f'<div class="note rv" data-frac="0.95">{_fmt(sc.get("note", ""))}</div></div>'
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
            cls = "card hi pg" if st.get("hi") else "card pg"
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
        items = "".join(
            f'<div class="it rv" data-frac="{0.15 + i * 0.22:.3f}"><div class="nm">{_fmt(it["name"])}</div>'
            + "".join(f'<div class="ln">{_fmt(x)}</div>' for x in it.get("lines", [])) + "</div>"
            for i, it in enumerate(sc["items"]))
        body = (f'<div class="memo rv" data-at="0">'
                f'<div class="tt">{_fmt(sc["title"])}</div>{items}'
                f'<div class="ft rv" data-frac="{0.15 + len(sc["items"]) * 0.22 + 0.1:.3f}">{_fmt(sc.get("foot", ""))}</div></div>')
    else:
        raise ValueError(f"모르는 장면 종류: {t}")
    js = JS.replace("%SPEECH%", f"{max(speech, 0.01):.3f}")
    return (f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}"
            f'<div class="badge rv" data-frac="0.1">{badge_txt}</div><script>{js}</script></body></html>')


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
        hold_min = sc.get("hold", 0.0)
        dur = max(speech + TAIL, hold_min if not text else speech + TAIL)
        durs.append((raw, speech, dur))

    from playwright.sync_api import sync_playwright
    parts = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        for i, sc in enumerate(scenes):
            raw, speech, dur = durs[i]
            pg.set_content(_page(sc, brand, speech if speech > 0 else dur))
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
