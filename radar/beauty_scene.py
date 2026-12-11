"""뷰티 쇼츠(화이트 클리닉 톤) — 모션 그래픽 + 생성 영상 자리(플레이스홀더) + 데이터 그래프.

pattern_scene 의 모션 엔진(JS)·자막 분할·나레이션 싱크를 그대로 쓰고, 테마와 템플릿만 뷰티용으로 둔다.
  python -m radar.beauty_scene <brief.json>   → out/patterns/<brief>-beauty.mp4

템플릿(params는 브리프 장면의 "params")
  bt_clip   생성 영상(ComfyUI) 자리. shape=rect|circle, label=어떤 영상인지, sec=예상 길이, headline/chips(선택)
  bt_skin   피부층 단면 + 작은 분자 통과 / 큰 분자 튕김
  bt_dabars 분자 크기(달톤) 로그 막대 + 500 Da 기준선
  bt_source 근거 논문 카드
  bt_cards  번호 카드 목록(결론·방법)
"""
import json
import math
import subprocess
import sys
from pathlib import Path

from .pattern_scene import CSS, FPS, JS, OUT, ROOT, _anim_end, _auto_caps, _avatar_b64, _split_markup

INK, MUT, ACC, IVORY, BG = "#1E1E1E", "#7A736C", "#D97757", "#F3EFEA", "#FAFAFA"
PASS, BLOCK = "#6FA287", "#C98B7A"
TRACK, SOFT, CAPBG, CHIPBG, CHIPLINE, PHBG = "#E8E2DA", "#E7D9CE", "#fff", "#fff", "#E6DED5", "#FFF9F5"


def set_theme(dark: bool, accent: str | None = None):
    """dark=True: 자료 화면 블랙 바탕(인플루언서 코랄 배경과 통일)."""
    g = globals()
    if dark:
        g.update(INK="#F4F1EC", MUT="#A39C93", IVORY="#1C1C1C", BG="#0E0E0E", TRACK="#2A2A2A", SOFT="#3A3330",
                 CAPBG="#161616", CHIPBG="#1C1C1C", CHIPLINE="#333", PHBG="#1A1512")
    if accent:
        g["ACC"] = accent

def _beauty_css():
    return f"""
body{{background:{BG};color:{INK}}}
.tk{{display:inline-block;font:700 12px Menlo,monospace;letter-spacing:.12em;color:{ACC};border:1px solid {ACC};border-radius:999px;padding:4px 10px}}
.tt{{color:{INK};font-size:27px;margin-top:10px}}
.pg{{position:absolute;left:26px;right:76px;top:114px;height:3px;border-radius:2px;background:{TRACK};overflow:hidden}}
.pg i{{display:block;height:100%;background:{ACC};border-radius:2px}}
.cap span{{background:{CAPBG};color:{INK};border:1px solid {ACC};box-shadow:0 6px 18px rgba(217,119,87,.18);border-radius:16px;font-weight:600}}
.cap b.hl{{color:{ACC};font-weight:800}}
.avg .logo{{background:none;-webkit-text-fill-color:{ACC};color:{ACC}}}
.avw .av{{border-color:{ACC};box-shadow:0 0 16px rgba(217,119,87,.35)}}
.sk{{background:radial-gradient(circle,#fff 0%,#F2B49C 55%,transparent 75%)}}
.card{{position:absolute;background:{IVORY};border-radius:18px;box-shadow:0 2px 0 rgba(0,0,0,.03)}}
.ph{{position:absolute;border:2px dashed {ACC};background:repeating-linear-gradient(135deg,rgba(217,119,87,.07) 0 12px,transparent 12px 24px),{PHBG};
 display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:10px;padding:22px}}
.ph .tag{{display:inline-flex;align-items:center;gap:6px;font:700 12px Menlo,monospace;letter-spacing:.06em;color:#fff;background:{ACC};border-radius:999px;padding:5px 11px}}
.ph .lb{{position:static;width:auto;font:700 17px 'Apple SD Gothic Neo',sans-serif;color:{INK};line-height:1.45}}
.ph .sec{{font:500 12px Menlo,monospace;color:{MUT}}}
.hd{{position:absolute;left:26px;width:439px;font-weight:800;font-size:25px;line-height:1.35;color:{INK}}}
.hd em{{font-style:normal;color:{ACC}}}
.chipb{{position:absolute;padding:9px 14px;border-radius:999px;background:{CHIPBG};border:1px solid {CHIPLINE};font-weight:700;font-size:15px;color:{INK}}}
.lbl{{position:absolute;font:700 12px 'Apple SD Gothic Neo',sans-serif;color:{MUT}}}
"""

# 엔진에 없는 움직임 2개: drop(위→아래로 이동), bounce(떨어져 닿고 튕김)
JS_EXTRA = r"""
const _r0 = window.render;
window.render = (t) => {
  _r0(t);
  document.querySelectorAll('[data-pg]').forEach(el => { const [a, b, d] = el.dataset.pg.split(',').map(parseFloat);
    el.style.width = ((a + (b - a) * clamp(t / d)) * 100) + '%'; });
  document.querySelectorAll('[data-b="drop"],[data-b="bounce"]').forEach(el => {
    const kind = el.dataset.b, t0 = num(el, 't0', 0), d = num(el, 'd', .8), dy = num(el, 'dy', 100);
    const p = prog(t, t0, d);
    el.style.opacity = t >= t0 ? Math.min(1, (t - t0) / .25) * (el.dataset.fadeout && p >= 1 ? Math.max(0, 1 - (t - t0 - d) / .5) : 1) : 0;
    let y = dy * ease(p);
    if (kind === 'bounce' && p >= 1) { const k = t - t0 - d; y = dy - 18 * Math.exp(-3.2 * k) * Math.abs(Math.sin(7 * k)); }
    el.style.transform = `translateY(${y}px)`;
  });
};
"""


def _shell(kicker, title, body, caps, dur, env, p0, p1, avatar=None, talk=False, clear=False):
    cap_html = "".join(f'<span data-t0="{a}" data-t1="{b}">{txt}</span>' for a, b, txt in caps)
    js = JS.replace("%D%", str(dur)).replace("%ENV%", json.dumps(env or [])).replace("%GC%", "217,119,87").replace("%GA%", ACC)
    nobar = ".pg{display:none}" if AVATAR_URI.get("nobar") else ""
    clear_css = "html,body{background:transparent!important}" if clear else ""
    talk_css = ("html,body{background:transparent!important}.avg{display:none}"
                ".tk{color:#fff;border-color:rgba(255,255,255,.85);background:rgba(30,30,30,.28)}.tt{color:#fff;text-shadow:0 2px 10px rgba(0,0,0,.35)}"
                ".pg{background:rgba(255,255,255,.35)}.pg i{background:#fff}") if talk else ""
    talk_css += nobar + ".tk:empty{display:none}"
    if AVATAR_URI.get("label"):
        talk_css += ".avg .logo{font-weight:300;font-size:14px;letter-spacing:.14em}"
    return (f"<html><head><meta charset='utf-8'><style>{CSS}{_beauty_css()}{talk_css}{clear_css}</style></head><body>"
            f'<div class="pg"><i data-pg="{p0:.4f},{p1:.4f},{dur:.2f}" style="width:{p0 * 100:.1f}%"></i></div>'
            f'<div style="position:absolute;left:26px;top:128px;right:76px"><div class="tk">{kicker}</div><div class="tt">{title}</div></div>'
            f'<div id="ct" style="position:absolute;left:0;top:0;width:540px;height:960px;transform-origin:245px 0">{body}</div>'
            f'<div class="avg"><div class="logo">{AVATAR_URI.get("label") or "BBAI"}</div><div class="avw"><div class="glow"></div>'
            f'<svg class="arc" viewBox="0 0 102 102"><circle cx="51" cy="51" r="48" fill="none" stroke="{ACC}" stroke-width="1.5" stroke-linecap="round" stroke-dasharray="36 270"/></svg>'
            + "".join(f'<i class="sk" style="width:{1.5 + i % 3}px;height:{1.5 + i % 3}px" data-ang="{i * 60 + 18}" data-r="{50 + (i % 3) * 10}" '
                      f'data-speed="{.55 + (i % 4) * .13:.2f}" data-phase="{i * 1.13:.2f}"></i>' for i in range(6)) +
            (f'<div class="av"><img src="{avatar}" style="width:100%;height:100%;margin:0;object-fit:cover"></div></div></div>' if avatar else f'<div class="av"><img src="data:image/png;base64,{_avatar_b64()}"></div></div></div>') +
            f'<div class="cap">{cap_html}</div><script>{js}{JS_EXTRA}</script></body></html>')


# ---------------------------------------------------------------- 템플릿

PLAY = ('<svg width="12" height="12" viewBox="0 0 12 12"><path d="M2 1.5v9l8-4.5z" fill="#fff"/></svg>')


def bt_clip(p):
    """생성 영상 자리. 나중에 ComfyUI 영상으로 같은 위치·크기에 교체한다."""
    circle = p.get("shape") == "circle"
    w, h = (300, 300) if circle else (439, p.get("h", 400))
    x = 26 + (439 - w) / 2
    y = 230
    rad = "50%" if circle else "22px"
    h_ = [f'<div class="ph" data-a="pop" data-key="1" data-t0=".2" data-d=".9" data-s0=".9" data-ph="1.3" '
          f'style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:{rad}">'
          f'<span class="tag">{PLAY} COMFYUI 영상 자리</span><div class="lb">{p["label"]}</div>'
          f'<div class="sec">약 {p.get("sec", 4)}초 · 생성 영상으로 교체</div></div>']
    if p.get("stamp"):
        h_.append(f'<div data-a="pop" data-key="1" data-t0="1.1" data-d=".6" data-s0="1.8" style="position:absolute;left:{x + w / 2 - 110}px;top:{y + h / 2 + 40}px;width:220px;'
                  f'text-align:center;transform:rotate(-8deg);font:900 30px sans-serif;color:#D64541;border:4px solid #D64541;border-radius:12px;padding:6px 0;background:rgba(255,255,255,.85)">{p["stamp"]}</div>')
    yy = y + h + 22
    if p.get("headline"):
        h_.append(f'<div class="hd" data-a="slide" data-t0=".9" data-d=".7" style="top:{yy}px">{p["headline"]}</div>')
        yy += 40 * (p["headline"].count("<br>") + 1) + 14
    if p.get("chips"):
        h_.append(f'<div style="position:absolute;left:26px;top:{yy}px;width:439px;display:flex;gap:10px;flex-wrap:wrap">' + "".join(
            f'<div class="chipb" data-a="pop" data-t0="{1.3 + i * .25:.2f}" data-d=".5" style="position:static">{c}</div>' for i, c in enumerate(p["chips"])) + '</div>')
    if p.get("note"):
        h_.append(f'<div class="lbl" data-a="fade" data-t0="1.6" style="left:26px;top:{yy + (52 if p.get("chips") else 0)}px;width:439px;font-size:12px">{p["note"]}</div>')
    return p["kicker"], p["title"], "".join(h_)


def bt_gate(p):
    """좁은 문(500 Da) 위로 작은 공은 쏙, 거대한 공(30만 Da)은 쾅 부딪혀 튕김."""
    X, Y, W = 26, 250, 439
    gap_x, gap_w = X + 190, 60
    h_ = [f'<div data-a="fade" data-t0=".1" style="position:absolute;left:{X}px;top:{Y + 300}px;width:{gap_x - X}px;height:22px;border-radius:6px;background:#E3D3C8"></div>',
          f'<div data-a="fade" data-t0=".1" style="position:absolute;left:{gap_x + gap_w}px;top:{Y + 300}px;width:{X + W - gap_x - gap_w}px;height:22px;border-radius:6px;background:#E3D3C8"></div>',
          f'<div data-a="pop" data-key="1" data-t0=".4" data-d=".6" style="position:absolute;left:{gap_x - 14}px;top:{Y + 330}px;font:800 13px Menlo,monospace;color:#fff;background:{ACC};border-radius:999px;padding:4px 10px">500 Da</div>',
          f'<div class="lbl" data-a="fade" data-t0=".4" style="left:{X}px;top:{Y + 334}px">피부 관문</div>']
    # 작은 공: 쏙 통과
    h_.append(f'<div data-b="drop" data-t0=".8" data-d="1.0" data-dy="420" data-fadeout="1" style="position:absolute;left:{gap_x + 18}px;top:{Y - 60}px;opacity:0">'
              f'<div style="width:24px;height:24px;border-radius:50%;background:{PASS}"></div></div>')
    # 거대한 공: 쾅
    h_.append(f'<div data-b="bounce" data-t0="1.8" data-d=".8" data-dy="230" style="position:absolute;left:{gap_x - 70}px;top:{Y - 160}px;opacity:0">'
              f'<div style="width:200px;height:200px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#F3C0AD,{BLOCK} 70%);display:flex;align-items:center;justify-content:center;'
              f'text-align:center;font:900 22px sans-serif;color:#fff;line-height:1.25">콜라겐<br>300,000 Da</div></div>')
    h_.append(f'<div data-a="burst" data-t0="2.55" data-life="1.0" style="position:absolute;left:{gap_x + 150}px;top:{Y + 200}px;font:900 34px sans-serif;color:#D64541">쾅!</div>')
    return p["kicker"], p["title"], "".join(h_)


def bt_bignum(p):
    """거대한 숫자 카운트업 + 한 줄 펀치."""
    h_ = [f'<div data-a="count" data-key="1" data-t0=".2" data-d="1.4" data-to="{p["value"]}" data-dec="0" data-pre="{p.get("pre", "")}" data-suf="{p.get("unit", "")}" '
          f'style="position:absolute;left:20px;top:250px;width:450px;font:900 150px Apple SD Gothic Neo,sans-serif;letter-spacing:-.04em;color:{ACC};line-height:1">0</div>',
          f'<div class="hd" data-a="slide" data-t0="1.3" data-d=".6" style="top:440px">{p["line"]}</div>']
    if p.get("sub"):
        h_.append(f'<div class="lbl" data-a="fade" data-t0="1.8" style="left:26px;top:{440 + 44 * (p["line"].count("<br>") + 1) + 6}px;font-size:14px">{p["sub"]}</div>')
    return p["kicker"], p["title"], "".join(h_)


def bt_punch(p):
    """마지막 한 줄 타이포."""
    lines = p["lines"]
    h_ = []
    for i, ln in enumerate(lines):
        key = i == len(lines) - 1
        h_.append(f'<div data-a="pop" {"data-key=1 " if key else ""}data-t0="{.2 + i * .55:.2f}" data-d=".7" data-s0="{.6 if key else .85}" '
                  f'style="position:absolute;left:26px;top:{300 + i * 76}px;width:439px;font:900 {46 if key else 40}px Apple SD Gothic Neo,sans-serif;line-height:1.15;'
                  f'color:{ACC if key else INK};letter-spacing:-.02em">{ln}</div>')
    return p["kicker"], p["title"], "".join(h_)


def bt_skin(p):
    """피부 단면: 각질층(벽돌)·표피·진피(콜라겐 섬유). 작은 분자는 통과, 큰 분자는 튕김."""
    X, Y, W = 26, 250, 439
    bricks = []
    for r in range(3):
        off = 0 if r % 2 == 0 else 22
        for c in range(-1, 11):
            bx = c * 44 + off
            if bx + 40 < 0 or bx > W:
                continue
            bricks.append(f'<rect x="{max(0, bx)}" y="{86 + r * 16}" width="{min(40, W - max(0, bx))}" height="13" rx="3" fill="#EAD5C7"/>')
    fibers = "".join(f'<path d="M0 {250 + k * 34} C 80 {236 + k * 34}, 160 {266 + k * 34}, 240 {250 + k * 34} S 400 {236 + k * 34}, 439 {250 + k * 34}" '
                     f'stroke="#E2A48E" stroke-width="3" fill="none" opacity=".7"/>' for k in range(5))
    cells = "".join(f'<circle cx="{18 + c * 37 + (r % 2) * 18}" cy="{158 + r * 26}" r="9" fill="#F7E3DA" stroke="#EBC9BA"/>' for r in range(3) for c in range(12))
    svg = (f'<svg data-a="fade" data-t0=".1" data-d=".6" style="position:absolute;left:{X}px;top:{Y}px" width="{W}" height="430" viewBox="0 0 {W} 430">'
           f'<rect x="0" y="80" width="{W}" height="54" fill="#F6E7DE"/>{"".join(bricks)}'
           f'<rect x="0" y="134" width="{W}" height="90" fill="#FBEEE8"/>{cells}'
           f'<rect x="0" y="224" width="{W}" height="206" fill="#F8E0D5"/>{fibers}'
           f'<line x1="0" y1="80" x2="{W}" y2="80" stroke="{ACC}" stroke-width="2" stroke-dasharray="6 5"/></svg>')
    h_ = [svg,
          f'<div class="lbl" data-a="fade" data-t0=".5" style="left:{X + 6}px;top:{Y + 112}px;color:#9B6E5C">각질층</div>',
          f'<div class="lbl" data-a="fade" data-t0=".6" style="left:{X + 6}px;top:{Y + 204}px;color:#9B6E5C">표피</div>',
          f'<div class="lbl" data-a="fade" data-t0=".7" style="left:{X + 6}px;top:{Y + 404}px;color:#9B6E5C">진피 · 콜라겐</div>',
          f'<div data-a="pop" data-key="1" data-t0=".9" data-d=".6" style="position:absolute;left:{X + 6}px;top:{Y + 50}px;font:800 13px Menlo,monospace;color:#fff;background:{ACC};border-radius:999px;padding:5px 10px">500 Da 관문</div>']
    # 작은 분자: 위에서 떨어져 각질층을 지나 진피까지
    for i, (lab, cx) in enumerate(p.get("small", [["레티놀", 120], ["비타민C", 190], ["나이아신아마이드", 260]])):
        t0 = 1.6 + i * .35
        h_.append(f'<div data-b="drop" data-t0="{t0:.2f}" data-d="1.5" data-dy="250" style="position:absolute;left:{X + cx - 7}px;top:{Y + 20}px;opacity:0">'
                  f'<div style="width:14px;height:14px;border-radius:50%;background:{PASS};box-shadow:0 0 0 4px rgba(111,162,135,.2)"></div></div>')
        h_.append(f'<div class="lbl" data-a="fade" data-t0="{t0:.2f}" data-d=".4" style="left:{X + cx - 30}px;top:{Y - 2}px;width:60px;text-align:center;color:{PASS}">{lab}</div>')
    # 큰 분자: 콜라겐 덩어리가 내려와 각질층 위에서 튕김
    h_.append(f'<div data-b="bounce" data-key="1" data-t0="2.9" data-d=".9" data-dy="150" style="position:absolute;left:{X + 330}px;top:{Y - 150}px;opacity:0">'
              f'<div style="width:78px;height:78px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#F0B9A6,{BLOCK});display:flex;align-items:center;justify-content:center;'
              f'text-align:center;font:800 11px "Apple SD Gothic Neo",sans-serif;color:#fff;line-height:1.25">콜라겐<br>30만 Da</div></div>')
    h_.append(f'<div data-a="pop" data-key="1" data-t0="3.9" data-d=".5" style="position:absolute;left:{X + 300}px;top:{Y + 30}px;font:900 30px sans-serif;color:{BLOCK}">✕</div>')
    return p["kicker"], p["title"], "".join(h_)


def bt_dabars(p):
    """분자 크기 로그 막대. 500 Da 기준선 왼쪽=통과 가능, 오른쪽=막힘."""
    X, W, Y0, ROW = 26, 439, 250, 66
    lo, hi = math.log10(50), math.log10(1_000_000)
    sx = lambda da: (math.log10(da) - lo) / (hi - lo) * W
    h_ = [f'<div class="lbl" data-a="fade" data-t0=".1" style="left:{X}px;top:{Y0 - 30}px">분자 크기 (달톤, Da) · 가로축은 로그 눈금</div>']
    for i, (name, da) in enumerate(p["items"]):
        y = Y0 + i * ROW
        ok = da <= 500
        col = PASS if ok else BLOCK
        t0 = .4 + i * .3
        key = da == max(d for _, d in p["items"])
        h_.append(f'<div data-a="fade" data-t0="{t0:.2f}" data-d=".4" style="position:absolute;left:{X}px;top:{y}px;width:{W}px;display:flex;justify-content:space-between;'
                  f'font-weight:800;font-size:15px;color:{INK}"><span>{name}</span><span style="font-family:Menlo,monospace;color:{col}">'
                  + (f'<span data-a="count" data-t0="{t0:.2f}" data-d="1.0" data-to="{da / 10000:g}" data-dec="0" data-suf="만 Da">0</span></span></div>' if da >= 10000 else
                  f'<span data-a="count" data-t0="{t0:.2f}" data-d="1.0" data-to="{da}" data-dec="0" data-suf=" Da">0</span></span></div>'))
        h_.append(f'<div style="position:absolute;left:{X}px;top:{y + 28}px;width:{W}px;height:14px;border-radius:7px;background:{TRACK}"></div>')
        h_.append(f'<div data-a="grow" {"data-key=1 " if key else ""}data-t0="{t0 + .1:.2f}" data-d="{1.2 if key else .8}" data-w="{sx(da):.0f}" '
                  f'style="position:absolute;left:{X}px;top:{y + 28}px;height:14px;border-radius:7px;background:{col}"></div>')
    gx = X + sx(500)
    H = len(p["items"]) * ROW
    h_.append(f'<div data-a="fade" data-t0="1.8" data-d=".5" style="position:absolute;left:{gx:.0f}px;top:{Y0 + 18}px;height:{H - 10}px;border-left:2px dashed {ACC}"></div>')
    h_.append(f'<div data-a="pop" data-key="1" data-t0="1.9" data-d=".5" style="position:absolute;left:{gx - 34:.0f}px;top:{Y0 + H + 10}px;font:800 12px Menlo,monospace;color:#fff;background:{ACC};border-radius:999px;padding:4px 9px">500 Da</div>')
    h_.append(f'<div class="lbl" data-a="fade" data-t0="2.1" style="left:{X}px;top:{Y0 + H + 14}px;color:{PASS}">통과 가능</div>')
    h_.append(f'<div class="lbl" data-a="fade" data-t0="2.1" style="left:{X + W - 60}px;top:{Y0 + H + 14}px;color:{BLOCK}">막힘</div>')
    if p.get("note"):
        h_.append(f'<div class="hd" data-a="slide" data-t0="2.4" data-d=".6" style="top:{Y0 + H + 54}px;font-size:21px">{p["note"]}</div>')
    return p["kicker"], p["title"], "".join(h_)


def bt_source(p):
    """근거 논문 카드. mark=형광펜 칠할 구절."""
    paper = p["paper"]
    if p.get("mark"):
        paper = paper.replace(p["mark"], '<span style="position:relative;display:inline-block"><span data-a="wipe" data-t0="1.0" data-d=".7" '
                              'style="position:absolute;left:-2px;right:-2px;top:52%;height:44%;background:#F6C9A0"></span>'
                              f'<span style="position:relative">{p["mark"]}</span></span>')
    h_ = [f'<div class="card" data-a="pop" data-key="1" data-t0=".2" data-d=".8" style="left:26px;top:240px;width:439px;padding:24px 22px">'
          f'<div style="font:700 11px Menlo,monospace;letter-spacing:.1em;color:{ACC}">EVIDENCE · {p["journal"]}</div>'
          f'<div style="font:700 18px Georgia,serif;line-height:1.4;margin-top:12px;color:{INK}">{paper}</div>'
          f'<div style="font-size:13px;color:{MUT};margin-top:10px">{p["authors"]}</div></div>']
    for i, line in enumerate(p.get("points", [])):
        h_.append(f'<div data-a="slide" data-t0="{1.0 + i * .35:.2f}" data-d=".6" style="position:absolute;left:26px;top:{430 + i * 52}px;width:439px;display:flex;gap:10px;align-items:flex-start;'
                  f'font-weight:700;font-size:17px;line-height:1.4;color:{INK}"><span style="flex:0 0 8px;height:8px;margin-top:9px;border-radius:50%;background:{ACC}"></span><span>{line}</span></div>')
    return p["kicker"], p["title"], "".join(h_)


def bt_cards(p):
    """번호 카드 목록."""
    h_ = []
    for i, (t, sub) in enumerate(p["items"]):
        y = 240 + i * 96
        key = i == 0 and p.get("key_first", True)
        h_.append(f'<div class="card" data-a="slide" {"data-key=1 " if key else ""}data-t0="{.3 + i * .35:.2f}" data-d=".7" style="left:26px;top:{y}px;width:439px;height:82px;'
                  f'padding:14px 18px;display:flex;gap:14px;align-items:center;{"outline:2px solid " + ACC + ";" if key else ""}">'
                  f'<div style="flex:0 0 34px;height:34px;border-radius:50%;background:{ACC};color:#fff;display:flex;align-items:center;justify-content:center;font:800 15px Menlo,monospace">{i + 1}</div>'
                  f'<div><div style="font-weight:800;font-size:18px;color:{INK}">{t}</div><div style="font-size:13px;color:{MUT};margin-top:3px">{sub}</div></div></div>')
    return p["kicker"], p["title"], "".join(h_)


TEMPLATES = {"bt_gate": bt_gate, "bt_bignum": bt_bignum, "bt_punch": bt_punch, "bt_clip": bt_clip, "bt_skin": bt_skin, "bt_dabars": bt_dabars, "bt_source": bt_source, "bt_cards": bt_cards}


def _hl(txt, words):
    for w in words:
        if w and w in txt:
            txt = txt.replace(w, f'<b class="hl">{w}</b>', 1)
    return txt


def _keep_expr(src: str, cut: list, pad: float = .06, min_sil: float = .18) -> str:
    """구간 안의 무음(숨 고르는 틈)을 찾아, 말이 있는 부분만 남기는 select 식을 만든다. 무음이 없으면 빈 문자열."""
    import re as _re
    r = subprocess.run(["ffmpeg", "-hide_banner", *cut, "-i", src, "-vn", "-af", f"silencedetect=n=-34dB:d={min_sil}", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    full = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                                capture_output=True, text=True).stdout.strip() or 0)
    ss = float(cut[cut.index("-ss") + 1]) if "-ss" in cut else 0.0
    dur = float(cut[cut.index("-t") + 1]) if "-t" in cut else full - ss
    starts = [float(x) for x in _re.findall(r"silence_start: ([\d.]+)", r)]
    ends = [float(x) for x in _re.findall(r"silence_end: ([\d.]+)", r)]
    sil = list(zip(starts, ends + [dur] * (len(starts) - len(ends))))
    keep, t = [], 0.0
    for a, b in sil:
        a2, b2 = (a + pad if a > 0.05 else a), b - pad
        if a2 > t:
            keep.append((t, a2))
        t = max(t, b2)
    if t < dur:
        keep.append((t, dur))
    keep = [(a, b) for a, b in keep if b - a > .05]
    if not sil or not keep:
        return []
    return keep


def _cat(kind: str, src: str, keep: list, tail: str) -> str:
    """keep 구간만 잘라 이어 붙이는 필터. kind='a'(소리) | 'v'(영상). 끝에 tail 필터를 붙인 결과는 [{kind}out]."""
    if not keep:
        return f"{src}{tail}[{kind}out]" if tail else f"{src}null[{kind}out]" if kind == "v" else f"{src}anull[{kind}out]"
    k = len(keep)
    sp, tr, pts = ("asplit", "atrim", "asetpts") if kind == "a" else ("split", "trim", "setpts")
    f = f"{src}{sp}={k}" + "".join(f"[{kind}x{i}]" for i in range(k)) + ";"
    f += "".join(f"[{kind}x{i}]{tr}={a:.3f}:{b:.3f},{pts}=PTS-STARTPTS[{kind}y{i}];" for i, (a, b) in enumerate(keep))
    f += "".join(f"[{kind}y{i}]" for i in range(k)) + f"concat=n={k}:v={0 if kind == 'a' else 1}:a={1 if kind == 'a' else 0}"
    return f + (f",{tail}" if tail else "") + f"[{kind}out]"


def build(brief_path: str) -> Path:
    from playwright.sync_api import sync_playwright
    from dotenv import load_dotenv
    from .shorts_anim import _clova
    from .shorts_scene import VOICE_CHAR, _voice_envelope
    load_dotenv(ROOT / ".env")
    spec = json.loads(Path(brief_path).read_text(encoding="utf-8"))
    name = Path(brief_path).stem + "-beauty"
    work = OUT / name
    work.mkdir(parents=True, exist_ok=True)
    voice = {**VOICE_CHAR, **spec.get("voice", {})}
    set_theme(bool(spec.get("dark")), spec.get("accent"))
    AVATAR_URI["v"] = _face_uri(spec["avatar"]) if spec.get("avatar") else None
    AVATAR_URI["label"] = spec.get("avatar_label")
    AVATAR_URI["nobar"] = bool(spec.get("nobar"))
    AVATAR_URI["noai"] = bool(spec.get("noai"))
    n = len(spec["scenes"])
    parts, plan = [], []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for i, sc in enumerate(spec["scenes"]):
            mp3 = work / f"s{i}.mp3"
            spoken, shown = _split_markup(sc["narration"])
            ext = Path(spec["audio_dir"]).expanduser() / f"s{i + 1}.wav" if spec.get("audio_dir") else None
            if sc.get("src"):                       # 인플루언서 H3 클립 구간의 목소리
                cut = ["-ss", str(sc.get("ss", 0))] + (["-t", f'{sc["to"] - sc.get("ss", 0):.3f}'] if sc.get("to") else [])
                ext = work / f"s{i}.src.wav"
                keep = _keep_expr(str(Path(sc["src"]).expanduser()), cut) if spec.get("tighten") else ""
                sc["_keep"] = keep
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *cut, "-i", str(Path(sc["src"]).expanduser()), "-vn",
                                "-filter_complex", _cat("a", "[0:a]", keep, f"atempo={spec.get('speed', 1.0)}"), "-map", "[aout]",
                                "-ac", "1", "-ar", "44100", str(ext)], check=True)
            if ext and ext.exists():                # 외부에서 뽑은 음성(장면별 s1.wav~) 사용
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(ext), "-c:a", "libmp3lame", "-q:a", "2", str(mp3)], check=True)
            try:
                if ext and ext.exists():
                    raise StopIteration
                ok = _clova(spoken, voice["speaker"], voice["speed"], mp3)
            except StopIteration:
                ok = True
            except Exception as e:          # 클로바 키 만료 등 → 시험본은 Edge 신경망 음성으로 대체
                print("   클로바 실패 → Edge 음성 대체:", str(e)[:60])
                ok = False
            if not ok:
                subprocess.run([sys.executable, "-m", "edge_tts", "--voice", spec.get("edge_voice", "ko-KR-SunHiNeural"),
                                "--rate", spec.get("edge_rate", "+8%"), "--text", spoken, "--write-media", str(mp3)], check=True,
                               capture_output=True)
            speech = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)],
                                          capture_output=True, text=True).stdout.strip())
            kicker, title, body = TEMPLATES[sc["template"]](sc["params"])
            anim_end = _anim_end(body)
            sp = max(1.0, min(2.6, anim_end / (speech * .9)))
            phr = sc.get("caps") or _auto_caps(shown)
            total = sum(len(x) for x in phr)
            t, caps = .12, []
            for j, x in enumerate(phr):
                span = (speech - .2) * len(x) / total
                caps.append((round(t * sp, 3), round((t + span) * sp, 3) if j < len(phr) - 1 else 1e9, _hl(x, sc.get("hl", []))))
                t += span
            wav = work / f"s{i}.wav"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", "16000", str(wav)], check=True)
            env = [[round(x * sp, 3), y] for x, y in _voice_envelope(wav, speech)]
            scene_len = speech + sc.get("tail", .3)
            talk = bool(sc.get("talk"))
            if sc.get("nocap"):                     # 큰 글씨가 같은 말을 보여 주는 장면은 자막 생략
                caps = []
            if talk:
                sp = 1.0
                caps = [(a / 1, b, c) for a, b, c in caps]
            vbox = sc["params"].get("vbox")
            html = _shell(kicker, title, body, caps, scene_len * sp, env, i / n, (i + 1) / n, AVATAR_URI.get("v"), talk, clear=bool(vbox))
            v = work / f"s{i}.v.mp4"
            if talk or vbox:
                v = work / f"s{i}.ov.mov"
                enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                                        "-c:v", "png", "-f", "mov", str(v)], stdin=subprocess.PIPE)
            else:
                enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                                        "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", str(v)], stdin=subprocess.PIPE)
            pg = b.new_page(viewport={"width": 540, "height": 960}, device_scale_factor=2)
            pg.set_content(html)
            pg.wait_for_timeout(300)
            if not talk:
                pg.evaluate("fit(205, 748)")
            if vbox:
                rect = pg.evaluate("(()=>{const r=document.getElementById('vbox').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
            for f in range(int(scene_len * FPS)):
                pg.evaluate(f"render({f / FPS * sp})")
                enc.stdin.write(pg.screenshot(type="png", omit_background=bool(talk or vbox)))
            pg.close()
            enc.stdin.close()
            enc.wait()
            if vbox:                                  # 사진 칸에 모델 영상: 배경색 + 클립(둥근 모서리) + 투명 프레임
                bx, by, bw, bh = [round(c * 2) for c in rect]
                bx, by, bw, bh = bx - bx % 2, by - by % 2, bw - bw % 2, bh - bh % 2
                rmask = work / f"s{i}.rmask.png"
                from PIL import Image, ImageDraw
                mk = Image.new("L", (bw, bh), 0); ImageDraw.Draw(mk).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=36, fill=255); mk.save(rmask)
                vsrc = Path(vbox["src"]).expanduser()
                vcut = ["-ss", str(vbox.get("ss", 0))] + (["-t", f'{vbox["to"] - vbox.get("ss", 0):.3f}'] if vbox.get("to") else [])
                rate = vbox.get("rate", 1.0)
                # 선택: zoom(>1 확대)·cy(얼굴 중심 높이 0~1). 없으면 기존과 같음
                vz, vcy = vbox.get("zoom"), vbox.get("cy")
                vpre = ""
                if vz or vcy is not None:
                    vz = vz or 1.0; vcy = .5 if vcy is None else vcy; ar = bh / bw
                    vpre = (f"crop=w='min(iw,ih/{ar:.4f})/{vz}':h='min(iw,ih/{ar:.4f})*{ar:.4f}/{vz}':"
                            f"x='(iw-ow)/2':y='max(0,min(ih-oh,ih*{vcy}-oh/2))',")
                v2 = work / f"s{i}.v.mp4"
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=0x{BG.lstrip('#')}:s=1080x1920:r=30:d={scene_len:.3f}",
                                *vcut, "-i", str(vsrc), "-i", str(rmask), "-i", str(v),
                                "-filter_complex", f"[1:v]setpts=(PTS-STARTPTS)/{rate},fps=30,{vpre}scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh},format=rgba,tpad=stop_mode=clone:stop_duration=30[c];"
                                f"[2:v]format=gray,loop=-1:1:0[m];[c][m]alphamerge[cm];[0:v][cm]overlay={bx}:{by}:shortest=0[b1];[b1][3:v]overlay=0:0[o]",
                                "-map", "[o]", "-t", f"{scene_len:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", str(v2)], check=True)
                v = v2
            seg = work / f"s{i}.mp4"
            if talk:
                cut = ["-ss", str(sc.get("ss", 0))] + (["-t", f'{sc["to"] - sc.get("ss", 0):.3f}'] if sc.get("to") else [])
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *cut, "-i", str(Path(sc["src"]).expanduser()), "-i", str(v), "-i", str(mp3),
                                "-filter_complex", _cat("v", "[0:v]", sc.get("_keep") or [], "") + ";[vout]" + f"setpts=PTS/{spec.get('speed', 1.0)},scale=1080:1920:flags=lanczos,fps=30,tpad=stop_mode=clone:stop_duration=1,setsar=1[bg];[bg][1:v]overlay=0:0:shortest=0[o]",
                                "-map", "[o]", "-map", "2:a", "-af", "apad", "-t", f"{scene_len:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "1", str(seg)], check=True)
            elif sc.get("src") and spec.get("avatar_video"):
                # 오른쪽 아래 원형 프로필 = 같은 구간 H3 영상(입이 소리와 맞음). 위아래 전체를 원 높이에 맞추고 좌우는 배경색으로 채움
                D_ = 176                                        # 원 지름(px, 1080 기준) = 88css x2
                mask = work / "circle_mask.png"
                if not mask.exists():
                    from PIL import Image, ImageDraw
                    mk = Image.new("L", (D_, D_), 0); ImageDraw.Draw(mk).ellipse((0, 0, D_ - 1, D_ - 1), fill=255); mk.save(mask)
                cut = ["-ss", str(sc.get("ss", 0))] + (["-t", f'{sc["to"] - sc.get("ss", 0):.3f}'] if sc.get("to") else [])
                fill = spec.get("avatar_fill", ACC).lstrip("#")
                spd = spec.get("speed", 1.0)
                _aq = spec.get('avatar_sq')   # 12-06: 진우 원을 정사각 크롭으로 채움(양옆 주황 차이 제거)
                _avc = (f"crop=iw*{_aq}:iw*{_aq}:iw*{(1 - _aq) / 2}:ih*{spec.get('avatar_top', .0)}" if _aq else
                        f"crop=iw:iw*{spec.get('avatar_tall', 1.2)}:0:ih*{spec.get('avatar_top', .0)},pad=ih:ih:(ow-iw)/2:0:color=0x{fill}")
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(v), *cut, "-i", str(Path(sc["src"]).expanduser()), "-i", str(mask), "-i", str(mp3),
                                "-filter_complex",
                                _cat("v", "[1:v]", sc.get("_keep") or [], "") + ";[vout]" + f"setpts=PTS/{spd},fps=30,{_avc},scale={D_}:{D_}:flags=lanczos,format=rgba,"
                                f"tpad=stop_mode=clone:stop_duration=2[c];[2:v]format=gray,loop=-1:1:0[m];[c][m]alphamerge[cm];"
                                f"[0:v][cm]overlay={spec.get('avatar_xy', '708:1596')}:shortest=1[o]",
                                "-map", "[o]", "-map", "3:a", "-af", "apad", "-t", f"{scene_len:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "1", str(seg)], check=True)
            else:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(v), "-i", str(mp3), "-af", "apad", "-t", f"{scene_len:.3f}",
                                "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "1", str(seg)], check=True)
            parts.append(seg)
            start = sum(x["len"] for x in plan)
            plan.append({"scene": i + 1, "template": sc["template"], "start": round(start, 2), "len": round(scene_len, 2),
                         "media": sc.get("media", ""), "clip": sc["params"].get("label", "") if sc["template"] == "bt_clip" else ""})
            print(f"scene {i + 1} {sc['template']}: {scene_len:.1f}s")
        b.close()
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    out = OUT / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    (OUT / f"{name}.plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    return out



# ======================================================================
# 사진 위 오버레이 템플릿 (2026-12-04) — 이미지는 장면 params["img"] 경로, 좌표는 사진 비율(0~1)
# ======================================================================
IMG_CACHE = ROOT / "data" / "beauty_img"
PX, PY, PW = 26, 230, 439          # 사진 칸 위치·너비 (높이는 사진 비율대로)
RED = "#D64541"
ZOOM = 1.06                         # 사진 확대 크롭(우하단 워터마크 숨김). 오버레이 좌표도 같은 배율


def _img_uri(path: str) -> tuple:
    """큰 PNG → 900px JPEG 캐시 → data URI. (uri, 높이/너비 비율)"""
    import base64
    import hashlib
    from PIL import Image
    p = Path(path).expanduser()
    IMG_CACHE.mkdir(parents=True, exist_ok=True)
    out = IMG_CACHE / (hashlib.sha1(str(p).encode()).hexdigest()[:12] + ".jpg")
    im = Image.open(p)
    ratio = im.height / im.width
    if not out.exists():
        im.convert("RGB").resize((900, round(900 * ratio))).save(out, quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(out.read_bytes()).decode(), ratio


def _ov(o: dict, h: float) -> str:
    """오버레이 한 개 → HTML. o["t"]: hline / band / arrow / zone / vline / angle / mark"""
    X = lambda f: PX + f * PW * ZOOM
    Y = lambda f: PY + f * h * ZOOM
    t0 = o.get("t0", 1.0)
    lab = o.get("label", "")
    col = o.get("color", ACC if o.get("good") else RED)
    if o["t"] == "hline":
        return (f'<div data-a="wipe" data-t0="{t0}" data-d=".5" style="position:absolute;left:{PX}px;top:{Y(o["y"]):.0f}px;width:{PW}px;border-top:2px dashed {col}"></div>'
                + (f'<div data-a="fade" data-t0="{t0 + .2}" style="position:absolute;left:{PX + PW - 120}px;top:{Y(o["y"]) - 22:.0f}px;width:116px;text-align:right;'
                   f'font:800 12px sans-serif;color:{col};text-shadow:0 0 4px #fff,0 0 4px #fff">{lab}</div>' if lab else ""))
    if o["t"] == "band":
        return (f'<div data-a="fade" data-t0="{t0}" data-d=".6" style="position:absolute;left:{PX}px;top:{Y(o["y0"]):.0f}px;width:{PW}px;height:{Y(o["y1"]) - Y(o["y0"]):.0f}px;'
                f'background:{col}33;border-left:6px solid {col}"></div>'
                f'<div data-a="pop" data-key="1" data-t0="{t0 + .3}" data-d=".5" style="position:absolute;left:{PX + 10}px;top:{(Y(o["y0"]) + Y(o["y1"])) / 2 - 14:.0f}px;'
                f'font:800 14px sans-serif;color:#fff;background:{col};border-radius:999px;padding:4px 10px">{lab}</div>')
    if o["t"] == "arrow":
        right = o.get("dir", "right") == "right"      # 화살표가 가리키는 방향
        x, y = X(o["x"]), Y(o["y"])
        ax = x - 70 if right else x + 8
        return (f'<div data-a="pop" data-key="1" data-t0="{t0}" data-d=".5" data-ph="{o.get("ph", .5)}" style="position:absolute;left:{ax:.0f}px;top:{y - 16:.0f}px;'
                f'font:900 30px sans-serif;color:{col};text-shadow:0 0 6px #fff">{"➜" if right else "⬅"}</div>'
                + (f'<div data-a="fade" data-t0="{t0 + .2}" style="position:absolute;left:{ax - (10 if right else -10):.0f}px;top:{y + 18:.0f}px;font:800 12px sans-serif;color:{col};text-shadow:0 0 4px #fff">{lab}</div>' if lab else ""))
    if o["t"] == "zone":
        w, hh = o["w"] * PW, o["h"] * h
        return (f'<div data-a="pop" data-t0="{t0}" data-d=".6" style="position:absolute;left:{X(o["x"]) - w / 2:.0f}px;top:{Y(o["y"]) - hh / 2:.0f}px;width:{w:.0f}px;height:{hh:.0f}px;'
                f'border-radius:{o.get("r", "50%")};background:{o.get("fill", col + "40")};border:2px solid {col}"></div>'
                + (f'<div data-a="fade" data-t0="{t0 + .3}" style="position:absolute;left:{X(o["x"]) - 80:.0f}px;top:{Y(o["y"]) + hh / 2 + 4:.0f}px;width:160px;text-align:center;'
                   f'font:800 12px sans-serif;color:{col};text-shadow:0 0 4px #fff,0 0 4px #fff">{lab}</div>' if lab else ""))
    if o["t"] == "vline":
        y0, y1 = Y(o["y0"]), Y(o["y1"])
        return (f'<div data-a="growv" data-t0="{t0}" data-d=".7" data-h="{y1 - y0:.0f}" style="position:absolute;left:{X(o["x"]):.0f}px;top:{y0:.0f}px;width:0;height:0;border-left:3px solid {col}"></div>'
                f'<div data-a="pop" data-t0="{t0 + .5}" style="position:absolute;left:{X(o["x"]) - 9:.0f}px;top:{y0 - 14:.0f}px;font:900 18px sans-serif;color:{col}">▲</div>'
                f'<div data-a="pop" data-t0="{t0 + .5}" style="position:absolute;left:{X(o["x"]) - 9:.0f}px;top:{y1 - 8:.0f}px;font:900 18px sans-serif;color:{col}">▼</div>'
                + (f'<div data-a="fade" data-t0="{t0 + .6}" style="position:absolute;left:{X(o["x"]) + 10:.0f}px;top:{(y0 + y1) / 2 - 10:.0f}px;font:800 13px sans-serif;color:{col};text-shadow:0 0 4px #fff,0 0 4px #fff">{lab}</div>' if lab else ""))
    if o["t"] == "mark":           # ✕ / ○ 표시 + 짧은 가로 점선
        x, y = X(o["x"]), Y(o["y"])
        return (f'<div data-a="wipe" data-t0="{t0}" data-d=".4" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{o.get("w", .25) * PW:.0f}px;border-top:3px dashed {col}"></div>'
                f'<div data-a="pop" data-key="1" data-t0="{t0 + .3}" data-d=".5" style="position:absolute;left:{x - 34:.0f}px;top:{y - 18:.0f}px;font:900 26px sans-serif;color:{col};text-shadow:0 0 6px #fff">{o["m"]}</div>'
                + (f'<div data-a="fade" data-t0="{t0 + .3}" style="position:absolute;left:{x + o.get("w", .25) * PW + 6:.0f}px;top:{y - 9:.0f}px;font:800 13px sans-serif;color:{col};text-shadow:0 0 4px #fff,0 0 4px #fff">{lab}</div>' if lab else ""))
    if o["t"] == "angle":          # 꼭짓점 기준 고정선 + 회전선, 각도 숫자 카운트
        x, y, L = X(o["x"]), Y(o["y"]), o.get("len", 70)
        return (f'<div data-a="fade" data-t0="{t0}" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{L}px;height:0;border-top:3px solid {col};transform-origin:0 0;transform:rotate({o["base"]}deg)"></div>'
                f'<div data-b="rot" data-t0="{t0 + .4}" data-d="1.0" data-r0="{o["base"] + o["from"]}" data-r1="{o["base"] + o["to"]}" '
                f'style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{L}px;height:0;border-top:3px solid {col};transform-origin:0 0;opacity:0"></div>'
                f'<div style="position:absolute;left:{x - 96:.0f}px;top:{y - 56:.0f}px;font:900 26px Menlo,monospace;color:{col};text-shadow:0 0 6px #fff">'
                f'<span data-a="count" data-t0="{t0 + .4}" data-d="1.0" data-from="{o["from"]}" data-to="{o["to"]}" data-suf="°">0</span></div>'
                + (f'<div data-a="fade" data-t0="{t0 + .3}" style="position:absolute;left:{x - 96:.0f}px;top:{y - 24:.0f}px;font:700 11px sans-serif;color:{col};text-shadow:0 0 4px #fff">{lab}</div>' if lab else ""))
    return ""


def _photo(uri: str, h: float, extra: str = "", z: str = "") -> str:
    return (f'<div {extra} style="position:absolute;left:{PX}px;top:{PY}px;width:{PW}px;height:{h:.0f}px;border-radius:18px;overflow:hidden;{z}">'
            f'<img src="{uri}" style="width:100%;height:100%;object-fit:cover;display:block;transform:scale({ZOOM});transform-origin:0 0"></div>')


def _ai_badge(h: float, t0=.6) -> str:
    if AVATAR_URI.get("noai"):
        return ""
    return (f'<div data-a="fade" data-t0="{t0}" style="position:absolute;left:{PX + 10}px;top:{PY + h - 34:.0f}px;font:700 11px Menlo,monospace;color:#fff;'
            f'background:rgba(30,30,30,.55);border-radius:999px;padding:4px 10px">AI 시뮬레이션 · 실제 사람 아님</div>')


def _headline(p: dict, h: float, t0=.9) -> str:
    if not p.get("headline"):
        return ""
    return f'<div class="hd" data-a="slide" data-t0="{t0}" data-d=".6" style="top:{PY + h + 18:.0f}px">{p["headline"]}</div>'


def bt_photo(p):
    """사진 1장 + 오버레이(선·구역·화살표·각도)."""
    uri, r = _img_uri(p["img"])
    h = PW * r
    body = _photo(uri, h, 'data-a="pop" data-t0=".1" data-d=".7" data-s0=".96"')
    body += "".join(_ov(o, h) for o in p.get("ov", []))
    if p.get("ai", True):
        body += _ai_badge(h)
    body += _headline(p, h)
    return p["kicker"], p["title"], body


def bt_ba(p):
    """비포/애프터. mode=slider(가운데로 밀며 오른쪽이 애프터) | fade(겹쳐서 바뀜)."""
    ub, r = _img_uri(p["before"])
    ua, _ = _img_uri(p["after"])
    h = PW * r
    mode = p.get("mode", "slider")
    t1 = p.get("t1", 1.4)
    body = _photo(ub, h, 'data-a="pop" data-t0=".1" data-d=".6" data-s0=".96"')
    if mode == "slider":
        body += _photo(ua, h, f'data-b="reveal" data-t0="{t1}" data-d="1.2" data-to="{p.get("split", 50)}"', "clip-path:inset(0 0 0 100%)")
        body += (f'<div data-b="divider" data-t0="{t1}" data-d="1.2" data-to="{p.get("split", 50)}" style="position:absolute;left:{PX + PW}px;top:{PY}px;width:0;height:{h:.0f}px;'
                 f'border-left:3px solid #fff;box-shadow:0 0 8px rgba(0,0,0,.35);opacity:0"></div>')
        lab_b, lab_a = (PX + 12, PY + 12), (PX + PW - 92, PY + 12)
    else:
        body += _photo(ua, h, f'data-a="fade" data-t0="{t1}" data-d=".9"')
        lab_b, lab_a = (PX + 12, PY + 12), (PX + 12, PY + 12)
    body += (f'<div data-a="fade" data-t0=".4" style="position:absolute;left:{lab_b[0]}px;top:{lab_b[1]}px;font:800 13px Menlo,monospace;color:#fff;background:rgba(30,30,30,.6);border-radius:8px;padding:4px 10px">BEFORE</div>'
             f'<div data-a="pop" data-key="1" data-t0="{t1 + .5}" style="position:absolute;left:{lab_a[0]}px;top:{lab_a[1]}px;font:800 13px Menlo,monospace;color:#fff;background:{ACC};border-radius:8px;padding:4px 10px">AFTER</div>')
    body += "".join(_ov(o, h) for o in p.get("ov", []))
    body += _ai_badge(h) + _headline(p, h, t1 + .6)
    return p["kicker"], p["title"], body


def bt_ratio(p):
    """얼굴 세로 비율 막대 (예: 1 : 1 : 0.8)."""
    names, vals = p.get("names", ["상안부", "중안부", "하안부"]), p["vals"]
    unit = 130
    h_, y = [], 250
    for i, (n, v) in enumerate(zip(names, vals)):
        hh = unit * v
        t0 = .3 + i * .45
        key = i == len(vals) - 1
        h_.append(f'<div data-a="growv" {"data-key=1 " if key else ""}data-t0="{t0:.2f}" data-d=".7" data-h="{hh - 8:.0f}" style="position:absolute;left:170px;top:{y:.0f}px;width:150px;height:0;'
                  f'border-radius:14px;background:{ACC if key else SOFT}"></div>')
        h_.append(f'<div data-a="fade" data-t0="{t0 + .2:.2f}" style="position:absolute;left:26px;top:{y + hh / 2 - 12:.0f}px;width:130px;text-align:right;font-weight:800;font-size:16px;color:{INK}">{n}</div>')
        h_.append(f'<div style="position:absolute;left:340px;top:{y + hh / 2 - 22:.0f}px;font:900 34px Menlo,monospace;color:{ACC if key else INK}">'
                  f'<span data-a="count" data-t0="{t0 + .2:.2f}" data-d=".6" data-to="{v}" data-dec="{1 if v % 1 else 0}">0</span></div>')
        y += hh
    if p.get("note"):
        h_.append(f'<div class="hd" data-a="slide" data-t0="1.8" data-d=".6" style="top:{y + 20:.0f}px;font-size:21px">{p["note"]}</div>')
    return p["kicker"], p["title"], "".join(h_)


def bt_quote(p):
    """말풍선형 주문 카드 + 작은 사진."""
    uri, r = _img_uri(p["img"])
    w = 200
    h_ = [f'<div class="card" data-a="pop" data-key="1" data-t0=".2" data-d=".8" style="left:26px;top:240px;width:439px;padding:22px 22px 24px">'
          f'<div style="font:700 11px Menlo,monospace;letter-spacing:.1em;color:{ACC}">{p.get("tag", "미용실에서 이렇게")}</div>'
          f'<div style="font-weight:900;font-size:24px;line-height:1.45;margin-top:10px;color:{INK}">“{p["quote"]}”</div></div>',
          f'<div data-a="slide" data-t0="1.0" data-d=".7" style="position:absolute;left:{265 - w / 2}px;top:{430}px;width:{w}px;height:{w * r:.0f}px;border-radius:16px;overflow:hidden">'
          f'<img src="{uri}" style="width:100%;height:100%;object-fit:cover;transform:scale({ZOOM});transform-origin:0 0"></div>']
    return p["kicker"], p["title"], "".join(h_)


AVATAR_URI = {"v": None}


def _face_uri(path: str) -> str:
    """인물 사진에서 얼굴 부분 정사각형 크롭 → data URI (작은 원형 프로필용)."""
    import base64
    import io
    from PIL import Image
    im = Image.open(Path(path).expanduser()).convert("RGB")
    w, h = im.size
    side = w                                 # 폭 전체 정사각형 → 머리부터 가슴까지
    x0, y0 = 0, int(h * .02)
    buf = io.BytesIO()
    im.crop((x0, y0, x0 + side, y0 + side)).resize((300, 300)).save(buf, "JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def bt_talk(p):
    """인플루언서 전체 화면(H3 클립) 위에 얹는 글자. quote=주문 카드, lines=엔딩 큰 글씨."""
    h_ = []
    if p.get("quote"):
        h_.append(f'<div data-a="pop" data-key="1" data-t0=".5" data-d=".7" style="position:absolute;left:26px;top:560px;width:439px;padding:16px 20px;border-radius:18px;'
                  f'background:rgba(255,255,255,.92);box-shadow:0 8px 24px rgba(0,0,0,.18)">'
                  f'<div style="font:700 11px Menlo,monospace;letter-spacing:.1em;color:{ACC}">{p.get("tag", "이렇게 말해")}</div>'
                  f'<div style="font-weight:900;font-size:22px;line-height:1.4;margin-top:6px;color:#1E1E1E">“{p["quote"]}”</div></div>')
    for i, ln in enumerate(p.get("lines", [])):
        key = i == len(p["lines"]) - 1
        h_.append(f'<div data-a="pop" {"data-key=1 " if key else ""}data-t0="{.3 + i * .45:.2f}" data-d=".6" data-s0="{.6 if key else .85}" '
                  f'style="position:absolute;left:26px;top:{p.get("ly", 520) + i * 54}px;width:460px;font:900 {40 if key else 34}px Apple SD Gothic Neo,sans-serif;line-height:1.1;'
                  f'color:{"#FFE28A" if key else "#fff"};text-shadow:0 3px 14px rgba(0,0,0,.45)">{ln}</div>')
    return p.get("kicker", ""), p.get("title", ""), "".join(h_)


BP = "#FFFFFF"      # 설계도면 선 색(흰 점선), 강조는 ACC


def _img_uri_w(path: str, width: int = 1400) -> tuple:
    """확대(줌)용 고해상도 JPEG data URI."""
    import base64
    import hashlib
    from PIL import Image
    p = Path(path).expanduser()
    IMG_CACHE.mkdir(parents=True, exist_ok=True)
    out = IMG_CACHE / (hashlib.sha1(f"{p}|{width}|{p.stat().st_mtime}".encode()).hexdigest()[:12] + ".jpg")
    im = Image.open(p)
    ratio = im.height / im.width
    if not out.exists():
        im.convert("RGB").resize((width, round(width * ratio)), Image.LANCZOS).save(out, quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(out.read_bytes()).decode(), ratio


def _svg_ov(o: dict, VH: float) -> str:
    """설계도면 오버레이(SVG, 좌표는 사진 비율 0~1). 좌표계 가로 1000 / 세로 1000*비율."""
    X = lambda f: f * 1000
    Y = lambda f: f * VH
    t0, t1 = o.get("t0", .5), o.get("t1", 99)
    col = ACC if o.get("key") else o.get("color", BP)
    sw = o.get("w", 2.2)
    dash = 'stroke-dasharray="9 7"' if o.get("dash", True) else ""
    an = f'data-b="sv" data-t0="{t0}" data-t1="{t1}" data-d="{o.get("d", .5)}" style="opacity:0;visibility:hidden"'
    ns = 'vector-effect="non-scaling-stroke"'
    fs = o.get("fs", 44 if (o.get("key") and o["t"] in ("vdim", "hdim")) else 34)
    txt = lambda x, y, s, anchor="start", c=col: (f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="{anchor}" font-family="Menlo,monospace" font-weight="700" font-size="{fs}" '
                                                 f'fill="{c}" stroke="rgba(0,0,0,.55)" stroke-width="5" paint-order="stroke">{s}</text>')
    t = o["t"]
    if t == "grid":
        st = o.get("step", .1); g = []
        for i in range(1, int(1 / st)):
            g.append(f'<line x1="{X(i * st):.0f}" y1="0" x2="{X(i * st):.0f}" y2="{VH:.0f}" stroke="{BP}" stroke-opacity=".16" stroke-width="1" {ns}/>')
        for i in range(1, int(VH / (st * 1000)) + 1):
            g.append(f'<line x1="0" y1="{i * st * 1000:.0f}" x2="1000" y2="{i * st * 1000:.0f}" stroke="{BP}" stroke-opacity=".16" stroke-width="1" {ns}/>')
        return f'<g {an}>' + "".join(g) + '</g>'
    if t == "line":
        x0, y0, x1, y1 = X(o["x0"]), Y(o["y0"]), X(o["x1"]), Y(o["y1"])
        lab = txt(X(o.get("lx", o["x1"])), Y(o.get("ly", o["y1"])) - 10, o["label"], o.get("anchor", "end")) if o.get("label") else ""
        return f'<g {an}><line x1="{x0:.0f}" y1="{y0:.0f}" x2="{x1:.0f}" y2="{y1:.0f}" stroke="{col}" stroke-width="{sw}" {dash} {ns}/>{lab}</g>'
    if t == "vdim":     # 세로 치수선: 양끝 눈금 + 가운데 글자
        x, y0, y1 = X(o["x"]), Y(o["y0"]), Y(o["y1"])
        lab = txt(x + (18 if o.get("side", "r") == "r" else -18), (y0 + y1) / 2 + 9, o.get("label", ""), "start" if o.get("side", "r") == "r" else "end")
        return (f'<g {an}><line x1="{x:.0f}" y1="{y0:.0f}" x2="{x:.0f}" y2="{y1:.0f}" stroke="{col}" stroke-width="{sw}" {ns}/>'
                f'<line x1="{x - 14:.0f}" y1="{y0:.0f}" x2="{x + 14:.0f}" y2="{y0:.0f}" stroke="{col}" stroke-width="{sw}" {ns}/>'
                f'<line x1="{x - 14:.0f}" y1="{y1:.0f}" x2="{x + 14:.0f}" y2="{y1:.0f}" stroke="{col}" stroke-width="{sw}" {ns}/>{lab}</g>')
    if t == "hdim":     # 가로 치수선
        y, x0, x1 = Y(o["y"]), X(o["x0"]), X(o["x1"])
        lab = txt((x0 + x1) / 2, y - 16, o.get("label", ""), "middle")
        return (f'<g {an}><line x1="{x0:.0f}" y1="{y:.0f}" x2="{x1:.0f}" y2="{y:.0f}" stroke="{col}" stroke-width="{sw}" {ns}/>'
                f'<line x1="{x0:.0f}" y1="{y - 14:.0f}" x2="{x0:.0f}" y2="{y + 14:.0f}" stroke="{col}" stroke-width="{sw}" {ns}/>'
                f'<line x1="{x1:.0f}" y1="{y - 14:.0f}" x2="{x1:.0f}" y2="{y + 14:.0f}" stroke="{col}" stroke-width="{sw}" {ns}/>{lab}</g>')
    if t == "pt":       # 랜드마크 점 + 십자
        x, y = X(o["x"]), Y(o["y"])
        lab = txt(x + 16, y - 12, o["label"]) if o.get("label") else ""
        return (f'<g {an}><circle cx="{x:.0f}" cy="{y:.0f}" r="7" fill="none" stroke="{col}" stroke-width="{sw}" {ns}/>'
                f'<line x1="{x - 14:.0f}" y1="{y:.0f}" x2="{x + 14:.0f}" y2="{y:.0f}" stroke="{col}" stroke-width="1.2" {ns}/>'
                f'<line x1="{x:.0f}" y1="{y - 14:.0f}" x2="{x:.0f}" y2="{y + 14:.0f}" stroke="{col}" stroke-width="1.2" {ns}/>{lab}</g>')
    if t == "ell":      # 영역(타원): 점선 테두리 + 옅은 채움
        cx, cy, rx, ry = X(o["cx"]), Y(o["cy"]), X(o["rx"]), Y(o["ry"])
        fill = o.get("fill", "none")
        lab = txt(cx, cy + ry + 34, o["label"], "middle") if o.get("label") else ""
        return (f'<g {an}><ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx:.0f}" ry="{ry:.0f}" transform="rotate({o.get("rot", 0)} {cx:.0f} {cy:.0f})" '
                f'fill="{fill}" stroke="{col}" stroke-width="{sw}" {dash} {ns}/>{lab}</g>')
    if t == "poly":
        pts = " ".join(f"{X(a):.0f},{Y(b):.0f}" for a, b in o["pts"])
        lab = txt(X(o["lx"]), Y(o["ly"]), o["label"], o.get("anchor", "middle")) if o.get("label") else ""
        return (f'<g {an}><polygon points="{pts}" fill="{o.get("fill", "none")}" stroke="{col}" stroke-width="{sw}" {dash} {ns}/>{lab}</g>')
    if t == "text":
        return f'<g {an}>{txt(X(o["x"]), Y(o["y"]), o["s"], o.get("anchor", "start"))}</g>'
    if t == "ruler":    # 그래픽 자: 반투명 자 + 눈금 + 측정 구간 강조(y0~y1)
        x, ya, yb = X(o["x"]), Y(o.get("ya", .15)), Y(o.get("yb", .9))
        w = 46; tk = []
        n = int((yb - ya) / 12)
        for k in range(n + 1):
            yy = ya + k * 12; L_ = 22 if k % 5 == 0 else 11
            tk.append(f'<line x1="{x:.0f}" y1="{yy:.0f}" x2="{x + L_:.0f}" y2="{yy:.0f}" stroke="#1E1E1E" stroke-opacity=".7" stroke-width="1.2" {ns}/>')
        y0, y1 = Y(o["y0"]), Y(o["y1"])
        return (f'<g {an}><rect x="{x:.0f}" y="{ya:.0f}" width="{w}" height="{yb - ya:.0f}" rx="6" fill="rgba(255,255,255,.62)" stroke="rgba(255,255,255,.9)" stroke-width="1.5" {ns}/>'
                + "".join(tk) +
                f'<rect x="{x:.0f}" y="{y0:.0f}" width="{w}" height="{y1 - y0:.0f}" fill="rgba(254,139,109,.45)" stroke="{ACC}" stroke-width="2.5" {ns}/>'
                + (txt(x + w + 14, (y0 + y1) / 2 + 12, o["label"], "start", ACC) if o.get("label") else "") + '</g>')
    return ""


def bt_scan(p):
    """설계도면식 얼굴 분석: 사진(여러 장 크로스페이드) + SVG 점선·치수·영역 + 카메라 줌.
    p: imgs=[{src, t}], cam=[[t, x, y, s], ...], ov=[...], headline, tag(우상단 라벨), split=[left, right](좌우 비교)."""
    if p.get("vbox"):
        r = p["vbox"].get("ratio", 1.2414)
        h = PW * r
        VH = 1000 * r
        svg = (f'<svg viewBox="0 0 1000 {VH:.0f}" width="{PW}" height="{h:.0f}" style="position:absolute;left:0;top:0;overflow:visible">'
               + "".join(_svg_ov(o, VH) for o in p.get("ov", [])) + '</svg>')
        body = (f'<div id="vbox" style="position:absolute;left:{PX}px;top:{PY}px;width:{PW}px;height:{h:.0f}px;border-radius:18px">' + svg + '</div>')
        for tg in p.get("tags", []):
            pos = {"tl": f"left:{PX + 12}px;top:{PY + 12}px", "tr": f"right:{500 - PX - PW + 12}px;top:{PY + 12}px", "bl": f"left:{PX + 12}px;top:{PY + h - 40:.0f}px"}[tg.get("pos", "tl")]
            bg = ACC if tg.get("key") else "rgba(20,20,20,.62)"
            body += (f'<div data-b="tag" data-t0="{tg.get("t0", .3)}" data-t1="{tg.get("t1", 99)}" style="position:absolute;{pos};font:800 13px Menlo,monospace;color:#fff;'
                     f'background:{bg};border-radius:8px;padding:4px 10px;opacity:0">{tg["s"]}</div>')
        body += _headline(p, h, p.get("ht", .9))
        return p.get("kicker", ""), p.get("title", ""), body
    imgs = p["imgs"]
    u0, r = _img_uri_w(imgs[0]["src"])
    h = PW * r
    VH = 1000 * r
    cam = json.dumps(p.get("cam", [[0, .5, .5, 1]]))
    layers = [f'<img src="{u0}" style="position:absolute;left:0;top:0;width:{PW}px;height:{h:.0f}px;display:block">']
    for im in imgs[1:]:
        u, _ = _img_uri_w(im["src"])
        layers.append(f'<img data-a="fade" data-t0="{im["t"]}" data-d="{im.get("d", .8)}" src="{u}" style="position:absolute;left:0;top:0;width:{PW}px;height:{h:.0f}px;display:block;opacity:0">')
    svg = (f'<svg viewBox="0 0 1000 {VH:.0f}" width="{PW}" height="{h:.0f}" style="position:absolute;left:0;top:0;overflow:visible">'
           + "".join(_svg_ov(o, VH) for o in p.get("ov", [])) + '</svg>')
    body = (f'<div style="position:absolute;left:{PX}px;top:{PY}px;width:{PW}px;height:{h:.0f}px;border-radius:18px;overflow:hidden;'
            f'box-shadow:0 0 0 1px rgba(255,255,255,.12)">'
            f'<div data-b="cam" data-k=\'{cam}\' data-w="{PW}" data-h="{h:.0f}" style="position:absolute;left:0;top:0;width:{PW}px;height:{h:.0f}px;transform-origin:0 0">'
            + "".join(layers) + svg + '</div></div>')
    for tg in p.get("tags", []):     # 사진 위 고정 라벨(줌 영향 없음): {s, t0, t1, pos: tl|tr|bl}
        pos = {"tl": f"left:{PX + 12}px;top:{PY + 12}px", "tr": f"right:{500 - PX - PW + 12}px;top:{PY + 12}px",
               "bl": f"left:{PX + 12}px;top:{PY + h - 40:.0f}px"}[tg.get("pos", "tl")]
        bg = ACC if tg.get("key") else "rgba(20,20,20,.62)"
        body += (f'<div data-b="tag" data-t0="{tg.get("t0", .3)}" data-t1="{tg.get("t1", 99)}" style="position:absolute;{pos};font:800 13px Menlo,monospace;color:#fff;'
                 f'background:{bg};border-radius:8px;padding:4px 10px;opacity:0">{tg["s"]}</div>')
    body += _headline(p, h, p.get("ht", .9))
    return p.get("kicker", ""), p.get("title", ""), body


TEMPLATES.update({"bt_talk": bt_talk, "bt_photo": bt_photo, "bt_ba": bt_ba, "bt_ratio": bt_ratio, "bt_quote": bt_quote, "bt_scan": bt_scan})

JS_EXTRA += r"""
const _r1 = window.render;
window.render = (t) => {
  _r1(t);
  document.querySelectorAll('[data-b="rot"]').forEach(el => { const p = prog(t, num(el, 't0', 0), num(el, 'd', 1));
    el.style.opacity = t >= num(el, 't0', 0) ? 1 : 0;
    el.style.transform = `rotate(${num(el, 'r0', 0) + (num(el, 'r1', 0) - num(el, 'r0', 0)) * ease(p)}deg)`; });
  document.querySelectorAll('[data-b="reveal"]').forEach(el => { const p = ease(prog(t, num(el, 't0', 0), num(el, 'd', 1)));
    el.style.opacity = 1; el.style.transform = 'none';
    el.style.clipPath = `inset(0 0 0 ${100 - (100 - num(el, 'to', 50)) * p}%)`; });
  document.querySelectorAll('[data-b="divider"]').forEach(el => { const p = ease(prog(t, num(el, 't0', 0), num(el, 'd', 1)));
    el.style.opacity = t >= num(el, 't0', 0) ? 1 : 0; el.style.transform = `translateX(${-(100 - num(el, 'to', 50)) / 100 * 439 * p}px)`; });
  document.querySelectorAll('[data-b="sv"],[data-b="tag"]').forEach(el => {
    const a = ease(prog(t, num(el, 't0', 0), num(el, 'd', .45))) * (1 - ease(prog(t, num(el, 't1', 99), .35)));
    el.style.opacity = a; el.style.visibility = a < .01 ? 'hidden' : 'visible'; });
  document.querySelectorAll('[data-b="cam"]').forEach(el => {
    const K = JSON.parse(el.dataset.k), W = num(el, 'w', 439), H = num(el, 'h', 540);
    let k = K[0];
    if (t >= K[K.length - 1][0]) k = K[K.length - 1];
    else for (let i = 0; i < K.length - 1; i++) if (t >= K[i][0] && t < K[i + 1][0]) {
      const e = ease((t - K[i][0]) / Math.max(.001, K[i + 1][0] - K[i][0]));
      k = K[i].map((v, j) => v + (K[i + 1][j] - v) * e); break; }
    const s = k[3];
    let tx = W / 2 - k[1] * W * s, ty = H / 2 - k[2] * H * s;
    tx = Math.min(0, Math.max(W - W * s, tx)); ty = Math.min(0, Math.max(H - H * s, ty));
    el.style.transform = `translate(${tx}px, ${ty}px) scale(${s})`; });
};
"""


if __name__ == "__main__":
    print(build(sys.argv[1]))
