"""패턴 템플릿 모션 엔진 — 2026-10-21 탐님과 확정한 "패턴 카탈로그" 구현.

디자인은 Design 캔버스(삐빅 실전편 패턴 카탈로그)의 540x960 보드를 그대로 쓰고,
Playwright deviceScaleFactor=2 로 1080x1920 으로 뽑는다 (카탈로그와 픽셀 비율 동일).

모션 원칙(탐님 확정): 일정한 속도 금지 — 처음엔 천천히, 중간에 확 가속, 끝에 살짝 감속하며 멈춤.
  → 모든 이동·등장·그어짐은 easeInOut(quart). 핵심 요소만 easeInOutBack(살짝 튕김) + 글로우.
  "깔기(가볍게) → 핵심 터짐(크게) → 정리(잔잔)" 3박자.
부품(data-a): pop / slide / wipe / grow / fill / count / glow / flow / border / cut(자막)
사용: python -m radar.pattern_scene <template|all>   → out/patterns/<template>.mp4 (무음 시연본)
"""
import base64
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "patterns"
FPS = 30
AVATAR = ROOT / "data" / "avatar" / "mouth_open.png"

CSS = """
*{box-sizing:border-box;margin:0}
body{width:540px;height:960px;background:#050507;color:#fff;overflow:hidden;position:relative;
 font-family:"Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all}
.m{font-family:Menlo,"IBM Plex Mono",monospace}
[data-a]{opacity:0}
.tk{font:700 15px Menlo,monospace;color:#B59CFF;letter-spacing:.05em}
.tt{font-weight:800;font-size:28px;line-height:1.3;margin-top:6px}
.av{position:absolute;right:26px;top:30px;width:66px;height:66px;border-radius:50%;border:2px solid #8B5CF6;overflow:hidden;
 box-shadow:0 0 18px rgba(139,92,246,.45)}
.av img{width:136%;height:136%;object-fit:cover;margin:-18% 0 0 -18%}
.avg{position:absolute;right:98px;bottom:74px;display:flex;align-items:center;gap:10px}
.avg .logo{font-size:19px;font-weight:900;letter-spacing:.01em;background:linear-gradient(135deg,#8B5CF6,#5B2FD1);-webkit-background-clip:text;background-clip:text;color:transparent}
.avw{position:relative;width:88px;height:88px;flex-shrink:0}
.avw .av{position:absolute;inset:0;width:88px;height:88px}
.glow{position:absolute;inset:-18px;border-radius:50%;filter:blur(7px);background:radial-gradient(circle,#8B5CF6 0%,transparent 70%);opacity:0}
.arc{position:absolute;left:-7px;top:-7px;width:102px;height:102px;pointer-events:none}
.sk{position:absolute;left:50%;top:50%;width:3px;height:3px;border-radius:50%;pointer-events:none;opacity:0;background:radial-gradient(circle,#fff 0%,#B59CFF 55%,transparent 75%)}
.lg{display:inline-block;width:22px;height:22px;border-radius:6px;background:#fff;padding:2px;overflow:hidden;flex-shrink:0}
.lg img{width:100%;height:100%;object-fit:contain;display:block}
.nm{position:absolute;right:26px;top:100px;width:66px;text-align:center;font:700 10px Menlo,monospace;color:#B59CFF}
.cap{position:absolute;left:26px;right:76px;bottom:158px;display:flex;align-items:center;justify-content:center}
.cap span{background:rgba(16,12,28,.78);border:1px solid #8B5CF6;box-shadow:0 0 10px rgba(139,92,246,.45);border-radius:14px;padding:10px 18px;font-size:22px;font-weight:500;line-height:1.3;display:none;text-align:center;max-width:430px}
.bx{position:absolute;width:100px;height:100px;border-radius:14px;display:flex;align-items:center;justify-content:center;
 text-align:center;font-weight:800;font-size:15px;line-height:1.3;background:#050507}
.ar{position:absolute;font:300 26px Menlo,monospace;color:rgba(255,255,255,.85)}
.lb{position:absolute;width:100px;text-align:center;font:500 11px Menlo,monospace;color:rgba(255,255,255,.5)}
.ln{position:absolute;height:2px;transform-origin:0 0;
 background:repeating-linear-gradient(90deg,rgba(255,255,255,.8) 0 4px,transparent 4px 9px)}
.ci{position:absolute;border-radius:50%;display:flex;align-items:center;justify-content:center;text-align:center;font-weight:800;line-height:1.3}
.r{position:absolute;left:26px;width:439px;height:62px}
.r .k{position:absolute;left:0;top:0;font:500 14px Menlo,monospace;color:rgba(255,255,255,.8)}
.r .v{position:absolute;right:0;top:-2px;font:700 18px Menlo,monospace}
.r .t{position:absolute;left:0;right:0;top:34px;height:5px;border-radius:3px;background:rgba(255,255,255,.12);overflow:hidden}
.r .f{height:100%;width:0;border-radius:3px;background:#fff}
.sp{display:flex;justify-content:space-between;padding:9px 0;border-bottom:1px solid rgba(255,255,255,.2);font:500 12px Menlo,monospace;color:rgba(255,255,255,.65)}
.sp b{color:#C9B8FF;font-weight:700}
.chip{position:absolute;width:213px;height:62px;border:1.5px solid rgba(255,255,255,.4);border-radius:12px;background:#0b0b10;padding:9px 14px}
.chip b{display:block;font-size:20px;font-weight:800;color:#B59CFF;line-height:1.2}
.chip span{font:500 10px Menlo,monospace;color:rgba(255,255,255,.5)}
.hh{position:absolute;height:0;border-top:1.5px solid rgba(255,255,255,.85)}
.vv{position:absolute;width:0;border-left:1.5px solid rgba(255,255,255,.85)}
.nn{position:absolute;width:80px;height:36px;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:15px}
.cc{position:absolute;border-radius:50%;border:1.5px solid rgba(255,255,255,.8);transform-origin:0 50%}
.zz{position:absolute;text-align:center;width:90px;font-weight:800;font-size:13px;line-height:1.3}
.zz small{display:block;font:500 10px Menlo,monospace;color:rgba(255,255,255,.45);margin-top:3px}
.bb{position:absolute;border:1.5px solid rgba(255,255,255,.75);border-radius:14px;padding:12px 16px;font-size:15px;line-height:1.5;font-weight:500;background:#050507}
.who{position:absolute;font:700 10px Menlo,monospace;color:rgba(255,255,255,.45);letter-spacing:.06em}
.bx .im{position:absolute;inset:0;border-radius:12px;overflow:hidden}
.bx .im img{width:100%;height:100%;object-fit:cover}
.bx .im span{position:absolute;left:0;right:0;bottom:0;background:rgba(0,0,0,.62);font-size:12px;padding:5px 0}
"""

JS = r"""
const D = %D%;
const VOICEENV = %ENV%;   // [[시각, 0~1 음량]] — 캐릭터 글로우 파동용
const clamp = x => Math.max(0, Math.min(1, x));
const prog = (t, t0, d) => clamp((t - t0) / d);
// 박자: 처음 느리게 → 중간 확 가속 → 끝 살짝 감속(quart in-out)
const ease = x => x < .5 ? 8 * x * x * x * x : 1 - Math.pow(-2 * x + 2, 4) / 2;
// 핵심 요소: 같은 가감속 + 끝에서 살짝 튕기고 정착
const easeKey = x => { const c1 = 1.2, c2 = c1 * 1.525;
  return x < .5 ? (Math.pow(2 * x, 2) * ((c2 + 1) * 2 * x - c2)) / 2
                : (Math.pow(2 * x - 2, 2) * ((c2 + 1) * (2 * x - 2) + c2) + 2) / 2; };
const num = (el, k, def) => el.dataset[k] !== undefined ? parseFloat(el.dataset[k]) : def;

function glowOf(el, t) {
  const t0 = num(el, 't0', 0), te = el.dataset.tend !== undefined ? parseFloat(el.dataset.tend) : 1e9;
  let a = prog(t, t0, .35) * (1 - prog(t, te - .35, .35));
  const pulse = el.dataset.tend !== undefined ? 1 : (.65 + .35 * Math.sin((t - t0) * 2 * Math.PI / 1.5));
  a *= pulse;
  return a;
}

// 본문을 안전영역(위: 틱톡 탭 줄 아래 / 아래: 캐릭터·자막 줄 위)에 맞춰 축소·이동
window.fit = (T, B) => {
  const ct = document.getElementById('ct');
  let mn = 1e9, mx = -1e9;
  [...ct.children].forEach(e => { if (e.dataset.nofit) return; const r = e.getBoundingClientRect(); if (r.height === 0 && r.width === 0) return;
    mn = Math.min(mn, r.top); mx = Math.max(mx, r.bottom); });
  const s = Math.min(1, (B - T) / (mx - mn)), dy = T - mn * s;
  ct.style.transform = `translateY(${dy}px) scale(${s})`;
  return [s, dy];
};

window.render = (t) => {
  document.querySelectorAll('[data-a]').forEach(el => {
    const a = el.dataset.a, t0 = num(el, 't0', 0), d = num(el, 'd', .7);
    const key = el.dataset.key === '1';
    const p = prog(t, t0, d), e = key ? easeKey(p) : ease(p);
    let base = '';
    if (a === 'pop') {
      el.style.opacity = ease(prog(t, t0, d * .55));
      const s0 = num(el, 's0', .82);
      base = `scale(${s0 + (1 - s0) * e})`;
    } else if (a === 'slide') {
      el.style.opacity = ease(prog(t, t0, d * .7));
      base = `translateY(${(1 - e) * num(el, 'dy', 26)}px)`;
    } else if (a === 'fade') {
      el.style.opacity = e;
    } else if (a === 'wipe') {
      el.style.opacity = p > 0 ? 1 : 0;
      el.style.clipPath = `inset(0 ${(1 - e) * 100}% 0 0)`;
    } else if (a === 'grow') {
      el.style.opacity = p > 0 ? 1 : 0;
      el.style.width = (e * num(el, 'w', 100)) + 'px';
    } else if (a === 'growv') {
      el.style.opacity = p > 0 ? 1 : 0;
      el.style.height = (e * num(el, 'h', 100)) + 'px';
    } else if (a === 'fill') {
      el.style.opacity = 1;
      el.style.width = (e * num(el, 'pct', 100)) + '%';
    } else if (a === 'count') {
      el.style.opacity = p > 0 ? 1 : 0;
      const v = num(el, 'from', 0) + (num(el, 'to', 0) - num(el, 'from', 0)) * e;
      el.textContent = (el.dataset.pre || '') + v.toFixed(num(el, 'dec', 0)) + (el.dataset.suf || '');
    } else if (a === 'type') {      // 띠딕띠딕: 글자가 한 칸씩 끊겨서 찍힘
      const full = el.dataset.txt, n = Math.floor(full.length * clamp((t - t0) / d) + 1e-6);
      el.style.opacity = t >= t0 ? 1 : 0;
      el.textContent = t >= t0 ? full.slice(0, n) + (n < full.length ? '▍' : '') : '';
    } else if (a === 'glow') {
      const g = glowOf(el, t);
      el.style.opacity = 1;
      el.style.boxShadow = g > .01 ? `0 0 0 ${3 + 2 * g}px rgba(%GC%,${.10 + .16 * g}),0 0 ${14 + 22 * g}px rgba(%GC%,${.25 + .45 * g})` : 'none';
      if (el.dataset.bc) el.style.borderColor = g > .15 ? '%GA%' : el.dataset.bc;
    } else if (a === 'flow') {
      el.style.opacity = p > 0 ? 1 : 0;
      el.style.width = (e * num(el, 'w', 100)) + 'px';
      el.style.backgroundPositionX = (-t * 42) + 'px';
    } else if (a === 'burst') {      // 만화식 별 반짝임: 톡 터졌다가 사라짐
      const L = num(el, 'life', 1.1);
      const inn = easeKey(prog(t, t0, L * .35)), out = 1 - ease(prog(t, t0 + L * .6, L * .4));
      el.style.opacity = t >= t0 ? Math.max(0, out) : 0;
      base = `scale(${inn}) rotate(${prog(t, t0, L) * 50 - 12}deg)`;
    } else if (a === 'sweep') {      // 도넛 차트가 시계방향으로 쓸어내며 그려짐
      el.style.opacity = p > 0 ? 1 : 0;
      const segs = el.dataset.seg.split(',').map(x => x.split(':')); let tot = 0; segs.forEach(g => tot += parseFloat(g[0]));
      let acc = 0, parts = [];
      segs.forEach(g => { const a0 = acc / tot * 360 * e, a1 = (acc + parseFloat(g[0])) / tot * 360 * e; parts.push(`${g[1]} ${a0}deg ${a1}deg`); acc += parseFloat(g[0]); });
      el.style.background = `conic-gradient(${parts.join(',')},transparent ${360 * e}deg 360deg)`;
    } else if (a === 'hop') {       // 선택 박스가 탁·탁·탁 건너뜀 (짧은 간격 + 가감속)
      const hops = el.dataset.hops.split(',').map(x => x.split(':').map(parseFloat));
      const tops = el.dataset.tops.split(',').map(parseFloat);
      let y = tops[hops[0][1]];
      hops.forEach((h, i) => {
        if (t >= h[0]) { const from = i ? tops[hops[i - 1][1]] : tops[h[1]];
          y = from + (tops[h[1]] - from) * ease(prog(t, h[0], h[2])); }
      });
      const g = .6 + .4 * Math.sin(t * 4.2);
      el.style.opacity = ease(prog(t, hops[0][0], .25));
      el.style.top = y + 'px';
      el.style.boxShadow = `0 0 0 ${3 + 2 * g}px rgba(%GC%,${.10 + .12 * g}),0 0 ${16 + 16 * g}px rgba(%GC%,${.3 + .3 * g})`;
    }
    if (el.dataset.ph !== undefined) {   // 가만히 있는 요소도 유영하듯 살짝 떠다님
      const ph = parseFloat(el.dataset.ph), on = prog(t, t0 + d, .8);
      base += ` translate(${Math.cos(t * .8 + ph) * 1.8 * on}px,${Math.sin(t * 1.15 + ph) * 3.2 * on}px)`;
    }
    if (base) el.style.transform = base;
  });
  // 캐릭터 장식 모션(2026-10-20 탐님 확정 그대로): 회전 호 + 반딧불이 + 음성 연동 글로우
  document.querySelectorAll('.pulse').forEach((r, i) => { const ph = (t * .8) % 1; r.style.opacity = (1 - ph) * .7; r.style.transform = `scale(${1 + ph * .5})`; });
  const arc = document.querySelector('.arc'); if (arc) arc.style.transform = `rotate(${(t * 55) % 360}deg)`;
  document.querySelectorAll('.sk').forEach(sp => {
    const ang = parseFloat(sp.dataset.ang) * Math.PI / 180, r = parseFloat(sp.dataset.r);
    const spd = parseFloat(sp.dataset.speed), ph = parseFloat(sp.dataset.phase);
    const bob = Math.sin(t * spd + ph) * 8, drift = Math.cos(t * spd * .6 + ph) * 6;
    sp.style.transform = `translate(${Math.cos(ang) * r + drift - 1.5}px,${Math.sin(ang) * r + bob - 1.5}px)`;
    const tw = (Math.sin(t * (1.1 + spd) + ph * 2) + 1) / 2;
    sp.style.opacity = Math.max(0, tw - .35) * 1.5;
  });
  const glow = document.querySelector('.glow');
  if (glow) {
    let lvl = 0;
    if (VOICEENV.length) {
      for (let i = 0; i < VOICEENV.length; i++) {
        if (VOICEENV[i][0] > t) {
          const a2 = VOICEENV[Math.max(0, i - 1)], b2 = VOICEENV[i];
          const q = b2[0] > a2[0] ? (t - a2[0]) / (b2[0] - a2[0]) : 0;
          lvl = a2[1] + (b2[1] - a2[1]) * Math.max(0, Math.min(1, q)); break;
        }
        lvl = VOICEENV[i][1];
      }
    } else { lvl = .25 + .2 * Math.sin(t * 3.1); }   // 음성 없는 시연본은 숨 쉬듯
    glow.style.opacity = Math.min(.85, .12 + lvl * .68);
    glow.style.transform = `scale(${1 + lvl * .6})`;
  }
  document.querySelectorAll('.cap span').forEach(s => {
    s.style.display = (t >= num(s, 't0', 0) && t < num(s, 't1', 1e9)) ? 'inline-block' : 'none';
  });
};
"""


def _avatar_b64() -> str:
    return base64.b64encode(AVATAR.read_bytes()).decode()


CSS_CREW = """
body{background:#E7E4DD;color:#3A372E}
.tk{color:#E2672A;font-family:"Apple SD Gothic Neo","Noto Sans KR",sans-serif;font-weight:800;letter-spacing:.02em}
.tt{color:#3A372E}
.cap span{background:rgba(58,55,46,.88);color:#fff}
.m{font-family:Menlo,monospace}
.nu{background:#E7E4DD;box-shadow:-6px -6px 13px rgba(255,255,255,.9),6px 6px 14px rgba(150,144,124,.42)}
.ni{background:#E7E4DD;box-shadow:inset -3px -3px 7px rgba(255,255,255,.85),inset 3px 3px 8px rgba(150,144,124,.45)}
.cavg{position:absolute;right:98px;bottom:36px;display:flex;align-items:center;gap:10px}
.cavg .logo{font-size:17px;font-weight:900;color:#E2672A}
.cavg .bd{position:relative;width:88px;height:88px;border-radius:50%;display:flex;align-items:center;justify-content:center}
.cavg .bd .pulse{position:absolute;inset:-10px;border-radius:50%;border:2px solid rgba(226,103,42,.5);opacity:0}
.cavg .bd svg{width:50px;height:50px}
"""

CREW_AVATAR = (
    '<div class="cavg"><div class="logo">삐빅 크루</div><div class="bd nu"><div class="pulse"></div>'
    '<svg viewBox="0 0 50 50"><rect x="23" y="2" width="4" height="7" fill="#E2672A"/><circle cx="25" cy="3" r="3" fill="#E2672A"/>'
    '<rect x="8" y="10" width="34" height="28" rx="8" fill="#3A372E"/><rect x="14" y="17" width="9" height="9" rx="2" fill="#F2954B"/>'
    '<rect x="27" y="17" width="9" height="9" rx="2" fill="#F2954B"/><rect x="19" y="31" width="12" height="3" rx="1.5" fill="#E7E4DD"/>'
    '<rect x="14" y="40" width="22" height="8" rx="4" fill="#C9C2B0"/></svg></div></div>')


def _shell(kicker: str, title: str, body: str, caps: list, dur: float, env: list | None = None, theme: str = "ai") -> str:
    if theme == "crew":
        cap_html = "".join(f'<span data-t0="{a}" data-t1="{b}">{txt}</span>' for a, b, txt in caps)
        js = (JS.replace("%D%", str(dur)).replace("%ENV%", json.dumps(env or []))
              .replace("%GC%", "226,103,42").replace("%GA%", "#E2672A"))
        return (f"<html><head><meta charset='utf-8'><style>{CSS}{CSS_CREW}</style></head><body>"
                f'<div style="position:absolute;left:26px;top:128px;right:76px"><div class="tk">{kicker}</div><div class="tt">{title}</div></div>'
                f'<div id="ct" style="position:absolute;left:0;top:0;width:540px;height:960px;transform-origin:245px 0">{body}</div>'
                f'{CREW_AVATAR}<div class="cap">{cap_html}</div><script>{js}</script></body></html>')
    return _shell_ai(kicker, title, body, caps, dur, env)


def _shell_ai(kicker: str, title: str, body: str, caps: list, dur: float, env: list | None = None) -> str:
    cap_html = "".join(f'<span data-t0="{a}" data-t1="{b}">{txt}</span>' for a, b, txt in caps)
    return (f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>"
            f'<div style="position:absolute;left:26px;top:128px;right:76px"><div class="tk">{kicker}</div><div class="tt">{title}</div></div>'
            f'<div id="ct" style="position:absolute;left:0;top:0;width:540px;height:960px;transform-origin:245px 0">{body}</div>'
            f'<div class="avg"><div class="logo">BBAI</div><div class="avw"><div class="glow"></div>'
            f'<svg class="arc" viewBox="0 0 102 102"><circle cx="51" cy="51" r="48" fill="none" stroke="#B59CFF" stroke-width="1.5" stroke-linecap="round" stroke-dasharray="36 270"/></svg>'
            + "".join(f'<i class="sk" style="width:{1.5 + i % 3}px;height:{1.5 + i % 3}px" data-ang="{i * 60 + 18}" data-r="{50 + (i % 3) * 10}" '
                      f'data-speed="{.55 + (i % 4) * .13:.2f}" data-phase="{i * 1.13:.2f}"></i>' for i in range(6)) +
            f'<div class="av"><img src="data:image/png;base64,{_avatar_b64()}"></div></div></div>'
            f'<div class="cap">{cap_html}</div>'
            f"<script>{JS.replace('%D%', str(dur)).replace('%ENV%', json.dumps(env or [])).replace('%GC%', '139,92,246').replace('%GA%', '#B59CFF')}</script></body></html>")


# ---------------------------------------------------------------- 템플릿

def t_flow(p=None) -> tuple:
    """단계 흐름(01 변화 A→B): 점선 → 파선 → 실선 3단계"""
    body = """
    <div class="bx" data-a="pop" data-t0=".4" data-d=".9" style="left:26px;top:350px;border:2px dotted rgba(255,255,255,.9)">키워드<br>A</div>
    <div class="ar" data-a="wipe" data-t0="1.2" data-d=".7" style="left:132px;top:370px">→</div>
    <div class="bx" data-a="pop" data-t0="1.8" data-d=".9" style="left:180px;top:350px;border:2px dashed rgba(255,255,255,.9)">키워드<br>B</div>
    <div class="ar" data-a="wipe" data-t0="2.6" data-d=".7" style="left:286px;top:370px">→</div>
    <div class="bx" data-a="pop" data-key="1" data-t0="3.2" data-d="1.1" data-s0=".6" style="left:334px;top:350px;border:2.5px solid #fff">키워드<br>C</div>
    <div class="bx" data-a="glow" data-t0="4.3" style="left:334px;top:350px;background:transparent;border:2.5px solid transparent"></div>
    <div class="lb" data-a="fade" data-t0=".9" data-d=".6" style="left:26px;top:462px">① 생각</div>
    <div class="lb" data-a="fade" data-t0="2.3" data-d=".6" style="left:180px;top:462px">② 말</div>
    <div class="lb" data-a="fade" data-t0="3.9" data-d=".6" style="left:334px;top:462px">③ 행동</div>
    """
    if p:
        imgs = ["data/evidence/deepseek-v4-1-flash-benchmark.png", "data/evidence/openrouter-rankings-left5.png", "data/evidence/openrouter-rankings-table.png"]
        for lab, im in zip("ABC", imgs):
            body = body.replace(f">키워드<br>{lab}<", ">" + _boxin(f"키워드 {lab}", im) + "<")
    caps = [(0.3, 1.8, "처음엔 생각만 하고"), (1.8, 3.2, "그다음 말로 꺼내고"), (3.2, 6, "결국 행동이 남아요")]
    return "flow", "KICKER", "제목이 들어가는 자리", body, caps


def t_hub(p=None) -> tuple:
    """허브 연결(02 얽힘 A·B·C): A·B가 먼저, 중앙 C가 핵심으로 터지고, 선이 C로 가속하며 연결"""
    body = """
    <div class="ln" data-a="flow" data-t0="2.4" data-d="1.3" data-w="262" style="left:76px;top:310px;transform:rotate(53.2deg)"></div>
    <div class="ln" data-a="flow" data-t0="2.7" data-d="1.3" data-w="262" style="left:389px;top:310px;transform:rotate(126.6deg)"></div>
    <div class="lb" data-a="fade" data-t0="3.6" data-d=".5" style="left:112px;top:405px;width:60px;background:#050507">관계 ①</div>
    <div class="lb" data-a="fade" data-t0="3.9" data-d=".5" style="left:300px;top:405px;width:60px;background:#050507">관계 ②</div>
    <div class="bx" data-a="pop" data-ph="0.3" data-t0=".4" data-d=".9" style="left:26px;top:260px;border:2px solid #fff">키워드<br>A</div>
    <div class="bx" data-a="pop" data-ph="2.1" data-t0=".8" data-d=".9" style="left:339px;top:260px;border:2px solid #fff">키워드<br>B</div>
    <div class="bx" data-a="pop" data-ph="4.0" data-key="1" data-t0="1.5" data-d="1.2" data-s0=".5" style="left:183px;top:470px;border:2px solid #B59CFF">키워드<br>C</div>
    <div class="bx" data-a="glow" data-ph="4.0" data-t0="3.8" data-d="1.2" style="left:183px;top:470px;background:transparent;border:2px solid transparent"></div>
    """
    if p:
        imgs = ["data/evidence/deepseek-v4-1-flash-benchmark.png", "data/evidence/openrouter-rankings-left5.png", "data/evidence/openrouter-rankings-table.png"]
        for lab, im in zip("ABC", imgs):
            body = body.replace(f">키워드<br>{lab}<", ">" + _boxin(f"키워드 {lab}", im) + "<")
    caps = [(0.3, 1.5, "A와 B가 있는데"), (1.5, 3.3, "여기에 C가 끼어들고"), (3.3, 6, "셋이 얽혀 있어요")]
    return "hub", "KICKER", "제목이 들어가는 자리", body, caps


def t_compare(p=None) -> tuple:
    """A vs B 비교(03 월등): 큰 원이 부풀고 배수가 카운트업"""
    body = """
    <div class="ci" data-a="pop" data-key="1" data-t0=".5" data-d="1.4" data-s0=".35" style="left:26px;top:300px;width:230px;height:230px;border:3px solid #fff;font-size:20px">키워드 A<br>29.6T</div>
    <div class="ci" data-a="glow" data-t0="3.6" style="left:26px;top:300px;width:230px;height:230px;border:3px solid transparent"></div>
    <div class="ci" data-a="pop" data-t0="1.6" data-d=".9" style="left:316px;top:385px;width:100px;height:100px;border:1.5px solid rgba(255,255,255,.55);font-size:13px;color:rgba(255,255,255,.75)">키워드 B<br>6.47T</div>
    <div class="ln" data-a="flow" data-t0="2.4" data-d="1.0" data-w="50" style="left:262px;top:408px"></div>
    <div data-a="count" data-t0="2.6" data-d="1.6" data-from="1" data-to="4.6" data-dec="1" data-pre="×" class="m" style="position:absolute;left:150px;top:560px;font:700 44px Menlo,monospace;color:#B59CFF">×1.0</div>
    <div data-a="fade" data-t0="4.2" data-d=".7" style="position:absolute;left:26px;top:640px;font:500 12px Menlo,monospace;color:rgba(255,255,255,.45)">A ≫ B · 배수는 카운트업</div>
    """
    caps = [(0.4, 1.7, "한쪽이 압도적이에요"), (1.7, 3.5, "다른 쪽은 작고"), (3.5, 6, "차이는 거의 다섯 배")]
    return "compare", "KICKER", "제목이 들어가는 자리", body, caps


def t_rows(p=None) -> tuple:
    """행 리스트(08 순위) — 박스가 위에서 차라락 → 안의 글자가 띠딕띠딕 → 막대가 촥 → 선택 박스가 탁탁탁"""
    rows = [("KEYWORD A", 29.6, 100, 1), ("KEYWORD B", 11.9, 40, 1), ("KEYWORD C", 9.57, 32, 2),
            ("KEYWORD D", 8.22, 28, 2), ("KEYWORD E", 7.82, 26, 2)]
    tops = [196 + i * 92 for i in range(5)]
    html = ['<div data-a="fade" data-t0=".25" data-d=".5" style="position:absolute;left:26px;top:166px;font:700 11px Menlo,monospace;color:rgba(255,255,255,.4);letter-spacing:.08em">RANKING — 기준·날짜</div>']
    for i, (k, v, pct, dec) in enumerate(rows):
        t0 = round(.55 + i * .15, 2)          # 차라락: 짧은 간격으로 연속 낙하
        col = "#B59CFF" if i == 0 else "#fff"
        html.append(
            f'<div data-a="slide" data-t0="{t0}" data-d=".75" data-dy="-46" style="position:absolute;left:26px;top:{tops[i]}px;width:439px;height:78px;'
            f'border:1.5px solid rgba(255,255,255,.28);border-radius:12px;background:#08080c">'
            f'<div class="m" style="position:absolute;left:16px;top:13px;font:700 11px Menlo,monospace;color:#B59CFF">0{i + 1}</div>'
            f'<div data-a="type" data-t0="{t0 + .35}" data-d=".5" data-txt="{k}" class="m" style="position:absolute;left:46px;top:11px;font:500 15px Menlo,monospace;color:rgba(255,255,255,.9)"></div>'
            f'<div data-a="count" data-t0="{t0 + .45}" data-d=".9" data-to="{v}" data-dec="{dec}" class="m" style="position:absolute;right:16px;top:9px;font:700 19px Menlo,monospace;color:{col}">0</div>'
            f'<div style="position:absolute;left:16px;right:16px;top:52px;height:5px;border-radius:3px;background:rgba(255,255,255,.12);overflow:hidden">'
            f'<div data-a="fill" data-t0="{t0 + .5}" data-d=".6" data-pct="{pct}" style="height:100%;width:0;border-radius:3px;background:{col}"></div></div></div>')
    hops = "3.1:0:.01,3.55:1:.16,3.85:2:.14,4.1:3:.13,4.3:4:.12,4.95:0:.55"
    html.append(f'<div data-a="hop" data-hops="{hops}" data-tops="{",".join(str(x) for x in tops)}" '
                f'style="position:absolute;left:26px;top:{tops[0]}px;width:439px;height:78px;border:2px solid #B59CFF;border-radius:12px;background:rgba(139,92,246,.10)"></div>')
    caps = [(0.5, 2.2, "순위가 이렇게 나오고"), (2.2, 3.9, "하나씩 짚어보면"), (3.9, 5.2, "끝까지 보면"), (5.2, 7, "1위가 압도적이에요")]
    return "rows", "KICKER", "제목이 들어가는 자리", "".join(html), caps


def t_chips(p=None) -> tuple:
    """칩+연결(11): 배경 수치 → 헤드라인 → 칩 순차 스캔 → 점선이 흘러 이어짐"""
    body = """
    <div style="position:absolute;left:26px;top:140px;width:439px">
      <div data-a="fade" data-t0=".2" data-d=".5" style="font:700 10px Menlo,monospace;color:rgba(255,255,255,.5);letter-spacing:.08em;margin-bottom:6px">SPEC SHEET — 실측 수치만</div>
      <div class="sp" data-a="slide" data-t0=".5" data-d=".6" data-dy="16"><span>1. KEYWORD A</span><b>29.6T</b></div>
      <div class="sp" data-a="slide" data-t0=".8" data-d=".6" data-dy="16"><span>2. KEYWORD B</span><b>11.9T</b></div>
      <div class="sp" data-a="slide" data-t0="1.1" data-d=".6" data-dy="16"><span>3. KEYWORD C</span><b>9.57T</b></div>
      <div class="sp" data-a="slide" data-t0="1.4" data-d=".6" data-dy="16"><span>4. KEYWORD D</span><b>8.22T</b></div>
    </div>
    <div data-nofit="1" style="position:absolute;left:0;right:0;top:330px;height:360px;background:linear-gradient(180deg,rgba(5,5,7,0),rgba(5,5,7,.94) 18%,rgba(5,5,7,.98) 55%,rgba(5,5,7,0))"></div>
    <div data-a="slide" data-key="1" data-t0="1.9" data-d="1.1" data-dy="24" style="position:absolute;left:38px;top:380px;font-weight:800;font-size:30px;line-height:1.3">메인 문장은<br><span style="color:#B59CFF">여기에 크게</span></div>
    <div class="chip" data-a="pop" data-t0="3.0" data-d=".7" style="left:26px;top:500px"><b>값 1</b><span>설명 라벨</span></div>
    <div class="chip" data-a="pop" data-t0="3.3" data-d=".7" style="left:252px;top:500px"><b>값 2</b><span>설명 라벨</span></div>
    <div class="chip" data-a="pop" data-t0="3.6" data-d=".7" style="left:26px;top:572px"><b>값 3</b><span>설명 라벨</span></div>
    <div class="chip" data-a="pop" data-t0="3.9" data-d=".7" style="left:252px;top:572px"><b>값 4</b><span>설명 라벨</span></div>
    <div class="chip" data-a="glow" data-t0="4.2" data-tend="4.9" data-bc="rgba(255,255,255,.4)" style="left:26px;top:500px;background:transparent"></div>
    <div class="chip" data-a="glow" data-t0="4.6" data-tend="5.3" data-bc="rgba(255,255,255,.4)" style="left:252px;top:500px;background:transparent"></div>
    <div class="ln" data-a="flow" data-t0="5.0" data-d="1.0" data-w="227" style="left:132px;top:489px;height:3px;background:repeating-linear-gradient(90deg,#B59CFF 0 6px,transparent 6px 12px)"></div>
    """
    caps = [(0.5, 2.0, "수치가 쭉 있는데"), (2.0, 4.2, "볼 건 이 네 개"), (4.2, 8, "1위와 2위를 이어보면")]
    return "chips", "KICKER", "제목이 들어가는 자리", body, caps


def _img(path: str) -> str:
    p = ROOT / path
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def _boxin(txt: str, img: str | None) -> str:
    return f'<div class="im"><img src="{_img(img)}"><span>{txt}</span></div>' if img else txt


def t_cards(p=None) -> tuple:
    """카드 리스트(12 정리카드 + R6 체크리스트): 줄이 차례로 내려앉고 번호·제목이 찍히고 ✓가 탁"""
    cols = ["#FF7A92", "#B59CFF", "#8FC1FF", "#7BE8AE"]
    h = ['<div data-a="fade" data-t0=".1" data-d=".4" style="position:absolute;left:26px;top:34px;font:700 12px Menlo,monospace;color:rgba(255,255,255,.55)">AT A GLANCE</div>']
    for i in range(4):
        top = 160 + i * 92
        t0 = round(.35 + i * .38, 2)
        h.append(
            f'<div data-a="slide" data-t0="{t0}" data-d=".55" data-dy="-26" style="position:absolute;left:26px;top:{top}px;width:439px;height:80px;border-bottom:1px solid rgba(255,255,255,.16)">'
            f'<div class="m" style="position:absolute;left:0;top:14px;font:700 26px Menlo,monospace;color:{cols[i]}">0{i + 1}</div>'
            f'<div data-a="type" data-t0="{t0 + .25}" data-d=".35" data-txt="항목 제목 {i + 1}" style="position:absolute;left:62px;top:12px;font-weight:800;font-size:17px"></div>'
            f'<div data-a="fade" data-t0="{t0 + .5}" data-d=".3" style="position:absolute;left:62px;top:42px;font-size:12px;color:rgba(255,255,255,.6)">• 한 줄 설명 (실측 수치)</div>'
            f'<div data-a="pop" data-key="1" data-t0="{t0 + .7}" data-d=".4" data-s0=".3" style="position:absolute;right:4px;top:18px;width:22px;height:22px;border-radius:6px;background:linear-gradient(135deg,#8B5CF6,#5B2FD1);color:#15101f;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:900">✓</div></div>')
    caps = [(0.3, 1.5, "정리하면 네 가지예요"), (1.5, 2.7, "하나씩 체크하고"), (2.7, 5, "이것만 기억하세요")]
    return "cards", "KICKER", "한 장 정리", "".join(h), caps


def t_window(p=None) -> tuple:
    """창 프레임(09 웹페이지 + R4 목업): 창이 좌→우로 열리고 캡처 이미지가 뜬 뒤 아래 리스트가 쭉"""
    img = _img("data/evidence/openrouter-rankings-left5.png")
    frame = ('<div data-a="wipe" data-t0=".2" data-d=".6" style="position:absolute;left:26px;top:140px;width:439px;height:330px;'
             'border:1.5px solid rgba(255,255,255,.8);border-radius:14px;overflow:hidden;background:#050507">'
             '<div style="height:34px;border-bottom:1.5px solid rgba(255,255,255,.8);display:flex;align-items:center;padding:0 14px">'
             '<span style="width:9px;height:9px;border-radius:50%;background:#ff5f57;margin-right:6px"></span>'
             '<span style="width:9px;height:9px;border-radius:50%;background:#febc2e;margin-right:6px"></span>'
             '<span style="width:9px;height:9px;border-radius:50%;background:#28c840"></span>'
             '<span class="m" style="margin-left:auto;font:700 10px Menlo,monospace;color:rgba(255,255,255,.5)">SOURCE TAG</span></div>'
             f'<div data-a="fade" data-t0=".7" data-d=".4" style="height:295px;background:#fbfbfd;display:flex;align-items:center;justify-content:center">'
             f'<img src="{img}" style="max-width:100%;max-height:100%"></div></div>')
    h = [frame,
         '<div data-a="fade" data-t0="1.2" data-d=".3" class="m" style="position:absolute;left:26px;top:490px;font:700 11px Menlo,monospace;color:rgba(255,255,255,.4);letter-spacing:.08em">NEXT — 이어서 보면</div>']
    names = [("6", "키워드", "7.34T"), ("7", "키워드(강조)", "6.47T"), ("8", "키워드", "6.23T"), ("9", "키워드", "5.29T")]
    for i, (r, n, v) in enumerate(names):
        t0 = round(1.35 + i * .22, 2)
        col = "#B59CFF" if i == 1 else "#fff"
        h.append(f'<div data-a="slide" data-t0="{t0}" data-d=".45" data-dy="18" style="position:absolute;left:26px;top:{516 + i * 46}px;width:439px;height:44px;border-bottom:1px solid rgba(255,255,255,.14);display:flex;align-items:center;gap:14px;font-weight:700;font-size:15px;color:{col}">'
                 f'<b class="m" style="font:700 15px Menlo,monospace;color:#B59CFF;width:24px">{r}</b>{n}<i class="m" style="margin-left:auto;font:500 13px Menlo,monospace;color:rgba(255,255,255,.55);font-style:normal">{v}</i></div>')
    h.append('<div data-a="glow" data-t0="2.6" style="position:absolute;left:20px;top:560px;width:451px;height:46px;border:1.5px solid #8B5CF6;border-radius:8px"></div>')
    caps = [(0.3, 1.4, "이 화면을 보면"), (1.4, 2.6, "이어서 아래쪽도"), (2.6, 5, "일곱 번째가 이거예요")]
    return "window", "KICKER", "제목이 들어가는 자리", "".join(h), caps


def t_tree(p=None) -> tuple:
    """분기 트리(05): 뿌리 → 가지가 그어지고 → 결과가 위에서 아래로, 정답만 보라"""
    b = """
    <div class="nn" data-a="pop" data-t0=".2" data-d=".5" style="left:26px;top:422px">조건</div>
    <div class="hh" data-a="grow" data-t0=".55" data-d=".35" data-w="32" style="left:106px;top:440px"></div>
    <div class="vv" data-a="growv" data-t0=".85" data-d=".5" data-h="200" style="left:138px;top:340px"></div>
    <div class="hh" data-a="grow" data-t0="1.25" data-d=".3" data-w="32" style="left:138px;top:340px"></div>
    <div class="hh" data-a="grow" data-t0="1.25" data-d=".3" data-w="32" style="left:138px;top:540px"></div>
    <div class="nn" data-a="pop" data-t0="1.5" data-d=".45" style="left:170px;top:322px">선택 A</div>
    <div class="nn" data-a="pop" data-t0="1.6" data-d=".45" style="left:170px;top:522px">선택 B</div>
    <div class="hh" data-a="grow" data-t0="1.95" data-d=".3" data-w="32" style="left:250px;top:340px"></div>
    <div class="vv" data-a="growv" data-t0="2.2" data-d=".4" data-h="100" style="left:282px;top:290px"></div>
    <div class="hh" data-a="grow" data-t0="2.55" data-d=".25" data-w="32" style="left:282px;top:290px"></div>
    <div class="hh" data-a="grow" data-t0="2.55" data-d=".25" data-w="32" style="left:282px;top:390px"></div>
    <div class="hh" data-a="grow" data-t0="2.0" data-d=".5" data-w="64" style="left:250px;top:540px"></div>
    <div class="nn" data-a="pop" data-key="1" data-t0="2.8" data-d=".6" data-s0=".5" style="left:314px;top:272px;color:#B59CFF">결과 1</div>
    <div class="nn" data-a="pop" data-t0="2.95" data-d=".45" style="left:314px;top:372px;color:rgba(255,255,255,.55)">결과 2</div>
    <div class="nn" data-a="pop" data-t0="3.05" data-d=".45" style="left:314px;top:522px;color:rgba(255,255,255,.55)">결과 3</div>
    <div class="nn" data-a="glow" data-t0="3.5" style="left:314px;top:272px;border-radius:10px;border:1.5px solid transparent"></div>
    """
    caps = [(0.3, 1.5, "이런 조건이 있을 때"), (1.5, 2.8, "두 갈래로 나뉘고"), (2.8, 5, "정답은 이쪽이에요")]
    return "tree", "KICKER", "제목이 들어가는 자리", b, caps


def t_loop(p=None) -> tuple:
    """반복 루프(06): 시도·실패가 ×100 돌고, 성공으로 가는 건 ×1"""
    b = """
    <div data-a="pop" data-t0=".2" data-d=".5" style="position:absolute;left:26px;top:408px;font-weight:800;font-size:26px">키워드A</div>
    <div data-a="pop" data-t0=".5" data-d=".5" style="position:absolute;left:178px;top:408px;font-weight:800;font-size:26px;color:rgba(255,255,255,.55)">키워드B</div>
    <div data-a="wipe" data-t0=".8" data-d=".55" style="position:absolute;left:56px;top:350px;width:150px;height:56px;border:1.5px solid rgba(255,255,255,.7);border-bottom:none;border-radius:75px 75px 0 0/56px 56px 0 0"></div>
    <div data-a="fade" data-t0="1.2" data-d=".2" style="position:absolute;left:48px;top:396px;font-size:12px">▼</div>
    <div data-a="count" data-t0="1.0" data-d=".9" data-from="1" data-to="100" data-pre="×" class="m" style="position:absolute;left:112px;top:326px;font:500 12px Menlo,monospace;color:rgba(255,255,255,.55)">×1</div>
    <div data-a="wipe" data-t0="1.3" data-d=".55" style="position:absolute;left:56px;top:446px;width:150px;height:56px;border:1.5px solid rgba(255,255,255,.7);border-top:none;border-radius:0 0 75px 75px/0 0 56px 56px"></div>
    <div data-a="fade" data-t0="1.7" data-d=".2" style="position:absolute;left:200px;top:488px;font-size:12px">▲</div>
    <div data-a="count" data-t0="1.5" data-d=".9" data-from="1" data-to="100" data-pre="×" class="m" style="position:absolute;left:112px;top:506px;font:500 12px Menlo,monospace;color:rgba(255,255,255,.55)">×1</div>
    <div data-a="wipe" data-t0="2.2" data-d=".8" style="position:absolute;left:56px;top:446px;width:350px;height:130px;border:1.5px solid rgba(255,255,255,.4);border-top:none;border-radius:0 0 175px 175px/0 0 130px 130px"></div>
    <div data-a="fade" data-t0="2.9" data-d=".2" style="position:absolute;left:400px;top:552px;font-size:12px">▲</div>
    <div data-a="fade" data-t0="2.8" data-d=".4" class="m" style="position:absolute;left:222px;top:590px;font:500 12px Menlo,monospace;color:rgba(255,255,255,.55)">×1</div>
    <div data-a="pop" data-key="1" data-t0="2.7" data-d=".7" data-s0=".4" style="position:absolute;left:316px;top:408px;font-weight:800;font-size:26px;color:#B59CFF;text-shadow:0 0 18px rgba(139,92,246,.8)">결과</div>
    """
    caps = [(0.3, 1.4, "시도하고 실패하고"), (1.4, 2.6, "백 번을 반복해야"), (2.6, 5, "성공은 단 한 번")]
    return "loop", "KICKER", "제목이 들어가는 자리", b, caps


def t_levels(p=None) -> tuple:
    """단계 동심원(07): 안쪽부터 한 겹씩 번지고 라벨이 찍히고, 현재 단계만 보라 점멸"""
    b = """
    <div class="cc" data-a="pop" data-t0="1.0" data-d=".6" data-s0=".3" style="left:26px;top:240px;width:400px;height:400px;border-color:rgba(255,255,255,.35)"></div>
    <div class="cc" data-a="pop" data-t0=".8" data-d=".6" data-s0=".3" style="left:26px;top:280px;width:320px;height:320px"></div>
    <div class="cc" data-a="pop" data-t0=".6" data-d=".6" data-s0=".3" style="left:26px;top:330px;width:220px;height:220px;border:2px solid #B59CFF"></div>
    <div class="cc" data-a="pop" data-t0=".4" data-d=".6" data-s0=".3" style="left:26px;top:380px;width:120px;height:120px"></div>
    <div class="cc" data-a="glow" data-t0="2.8" style="left:26px;top:330px;width:220px;height:220px;border:2px solid transparent"></div>
    <div data-a="grow" data-t0="1.3" data-d=".6" data-w="416" style="position:absolute;left:26px;top:440px;border-top:1.5px solid rgba(255,255,255,.8)"></div>
    <div data-a="fade" data-t0="1.9" data-d=".2" style="position:absolute;left:436px;top:432px;font-size:14px">▶</div>
    <div class="zz" data-a="pop" data-t0="1.5" data-d=".4" style="left:30px;top:390px">1단계<small>[ 키워드 ]</small></div>
    <div class="zz" data-a="pop" data-t0="1.7" data-d=".4" style="left:112px;top:455px;color:#B59CFF">2단계<small>[ 키워드 ]</small></div>
    <div class="zz" data-a="pop" data-t0="1.9" data-d=".4" style="left:205px;top:390px">3단계<small>[ 키워드 ]</small></div>
    <div class="zz" data-a="pop" data-t0="2.1" data-d=".4" style="left:318px;top:455px">4단계<small>[ 키워드 ]</small></div>
    """
    caps = [(0.3, 1.4, "작은 단계에서 시작해서"), (1.4, 2.7, "점점 넓어지고"), (2.7, 5, "지금은 여기쯤이에요")]
    return "levels", "KICKER", "제목이 들어가는 자리", b, caps


def t_chat(p=None) -> tuple:
    """대화창(10): 말풍선이 아래에서 밀려 올라오고 마지막 결론만 보라 글로우"""
    b = """
    <div class="who" data-a="fade" data-t0=".2" data-d=".3" style="left:30px;top:170px">A · 질문자</div>
    <div class="bb" data-a="slide" data-t0=".3" data-d=".5" data-dy="32" style="left:26px;top:188px;width:250px;border-radius:14px 14px 14px 3px">질문·상황이 들어가는 말풍선</div>
    <div class="who" data-a="fade" data-t0="1.1" data-d=".3" style="right:80px;top:268px;text-align:right">B · 답변자</div>
    <div class="bb" data-a="slide" data-t0="1.2" data-d=".5" data-dy="32" style="right:75px;top:286px;width:270px;border-radius:14px 14px 3px 14px;border-color:rgba(255,255,255,.45);color:rgba(255,255,255,.7)">답변이 들어가는 말풍선, 두 줄까지 들어갑니다</div>
    <div class="who" data-a="fade" data-t0="2.0" data-d=".3" style="left:30px;top:386px">A · 질문자</div>
    <div class="bb" data-a="slide" data-t0="2.1" data-d=".5" data-dy="32" style="left:26px;top:404px;width:210px;border-radius:14px 14px 14px 3px">후속 질문</div>
    <div class="who" data-a="fade" data-t0="2.9" data-d=".3" style="right:80px;top:470px;text-align:right;color:#B59CFF">B · 결론</div>
    <div class="bb" data-a="slide" data-key="1" data-t0="3.0" data-d=".6" data-dy="36" style="right:75px;top:488px;width:290px;border-radius:14px 14px 3px 14px;border-color:#B59CFF">결론 말풍선만 보라색 테두리·글로우로 강조</div>
    <div class="bb" data-a="glow" data-t0="3.7" style="right:75px;top:488px;width:290px;border-radius:14px 14px 3px 14px;border-color:transparent;background:transparent;color:transparent">결론 말풍선만 보라색 테두리·글로우로 강조</div>
    """
    caps = [(0.3, 1.2, "이렇게 물어보면"), (1.2, 2.1, "이렇게 답이 오고"), (2.1, 3.0, "다시 물어보면"), (3.0, 5, "결론은 이거예요")]
    return "chat", "KICKER", "제목이 들어가는 자리", b, caps


THEME_OF = {}
TEMPLATES = {"rows": t_rows, "flow": t_flow, "hub": t_hub, "compare": t_compare, "chips": t_chips,
             "hub_img": lambda: t_hub(True), "flow_img": lambda: t_flow(True), "cards": t_cards, "window": t_window, "tree": t_tree, "loop": t_loop, "levels": t_levels, "chat": t_chat}
DURATION = {"rows": 7.0, "flow": 6.0, "hub": 6.0, "compare": 6.0, "chips": 7.0, "hub_img": 6.0, "flow_img": 6.0, "cards": 5.0, "window": 5.0,
            "tree": 5.0, "loop": 5.0, "levels": 5.0, "chat": 5.0}
# 탐님 피드백(2026-10-21): rows는 최고, 나머지는 루즈 → 템포 상향 (강약·가감속 곡선은 그대로, 시간축만 압축)
SPEED = {"rows": 1.0, "flow": 1.35, "hub": 1.35, "compare": 1.35, "chips": 1.35,
         "hub_img": 1.35, "flow_img": 1.35, "cards": 1.2, "window": 1.2, "tree": 1.2, "loop": 1.2, "levels": 1.2, "chat": 1.2}


def render(name: str) -> Path:
    from playwright.sync_api import sync_playwright
    name_, kicker, title, body, caps = TEMPLATES[name]()
    dur = DURATION[name]
    sp = SPEED.get(name, 1.0)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{name}.mp4"
    html = _shell(kicker, title, body, caps, dur, None, THEME_OF.get(name, "ai"))
    (OUT / f"{name}.html").write_text(html, encoding="utf-8")
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", str(out)],
                           stdin=subprocess.PIPE)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 540, "height": 960}, device_scale_factor=2)
        pg.set_content(html)
        pg.wait_for_timeout(300)
        pg.evaluate("fit(205, 748)")
        for f in range(int(dur / sp * FPS)):
            pg.evaluate(f"render({f / FPS * sp})")
            enc.stdin.write(pg.screenshot(type="png"))
        b.close()
    enc.stdin.close()
    enc.wait()
    return out


# ======================================================================
# 제작용(parametrized) 템플릿 + 영상 빌더 — 2026-10-21
# 시연용 t_* 와 모양·모션은 같고, 글자·수치·이미지만 params 로 받는다.
# ======================================================================

def _logo(name: str, extra: str = "") -> str:
    """브랜드 심볼 타일 — 출처 페이지(openrouter.ai)가 쓰는 공개 아이콘을 흰 타일에 얹음"""
    if not name:
        return ""
    for ext, mime in (("png", "image/png"), ("svg", "image/svg+xml")):
        f = ROOT / "data" / "logos" / f"{name}.{ext}"
        if f.exists():
            return f'<span class="lg" style="{extra}"><img src="data:{mime};base64,{base64.b64encode(f.read_bytes()).decode()}"></span>'
    return ""


def _burst(x: float, y: float, t0: float, size: int = 34) -> str:
    """만화식 별 반짝임(강조용) — x,y는 별 중심"""
    star = ('<path d="M0,-46 C4,-14 14,-4 46,0 C14,4 4,14 0,46 C-4,14 -14,4 -46,0 C-14,-4 -4,-14 0,-46Z" '
            'fill="#fff" stroke="#B59CFF" stroke-width="5"/>')
    return (f'<div data-a="burst" data-t0="{t0}" data-life="1.1" style="position:absolute;left:{x - size / 2}px;top:{y - size / 2}px;width:{size}px;height:{size}px;'
            f'filter:drop-shadow(0 0 5px rgba(181,156,255,.95))">'
            f'<svg viewBox="-50 -50 100 100" width="{size}" height="{size}" style="overflow:visible">{star}</svg>'
            f'<svg viewBox="-50 -50 100 100" width="{size * .42:.0f}" height="{size * .42:.0f}" style="position:absolute;left:{size * .85:.0f}px;top:{-size * .35:.0f}px;overflow:visible">{star}</svg>'
            f'<svg viewBox="-50 -50 100 100" width="{size * .3:.0f}" height="{size * .3:.0f}" style="position:absolute;left:{-size * .45:.0f}px;top:{size * .8:.0f}px;overflow:visible">{star}</svg></div>')


def p_rows(p: dict) -> tuple:
    rows = p["rows"]                      # [[이름, 값, 막대%, 소수자리], ...]
    tops = [196 + i * 92 for i in range(len(rows))]
    html = [f'<div data-a="fade" data-t0=".25" data-d=".5" style="position:absolute;left:26px;top:166px;font:700 11px Menlo,monospace;color:rgba(255,255,255,.4);letter-spacing:.08em">{p.get("label", "RANKING")}</div>']
    for i, row in enumerate(rows):
        k, v, pct, dec = row[:4]
        lg = row[4] if len(row) > 4 else ""
        t0 = round(.55 + i * .15, 2)
        col = "#B59CFF" if i == 0 else "#fff"
        html.append(
            f'<div data-a="slide" data-t0="{t0}" data-d=".75" data-dy="-46" style="position:absolute;left:26px;top:{tops[i]}px;width:439px;height:78px;'
            f'border:1.5px solid rgba(255,255,255,.28);border-radius:12px;background:#08080c">'
            f'<div class="m" style="position:absolute;left:16px;top:13px;font:700 11px Menlo,monospace;color:#B59CFF">0{i + 1}</div>'
            f'{_logo(lg, "position:absolute;left:44px;top:9px")}'
            f'<div data-a="type" data-t0="{t0 + .35}" data-d=".5" data-txt="{k}" class="m" style="position:absolute;left:{76 if lg else 46}px;top:11px;font:500 15px Menlo,monospace;color:rgba(255,255,255,.9)"></div>'
            f'<div data-a="count" data-t0="{t0 + .45}" data-d=".9" data-to="{v}" data-dec="{dec}" data-suf="{p.get("unit", "")}" class="m" style="position:absolute;right:16px;top:9px;font:700 19px Menlo,monospace;color:{col}">0</div>'
            f'<div style="position:absolute;left:16px;right:16px;top:52px;height:5px;border-radius:3px;background:rgba(255,255,255,.12);overflow:hidden">'
            f'<div data-a="fill" data-t0="{t0 + .5}" data-d=".6" data-pct="{pct}" style="height:100%;width:0;border-radius:3px;background:{col}"></div></div></div>')
    n = len(rows)
    hops = "3.1:0:.01,3.55:1:.16,3.85:2:.14,4.1:3:.13,4.3:4:.12,4.95:0:.55" if n == 5 else "3.1:0:.01,3.6:1:.16,4.0:0:.5"
    html.append(f'<div data-a="hop" data-hops="{hops}" data-tops="{",".join(str(x) for x in tops)}" '
                f'style="position:absolute;left:26px;top:{tops[0]}px;width:439px;height:78px;border:2px solid #B59CFF;border-radius:12px;background:rgba(139,92,246,.10)"></div>')
    html.append(_burst(450, tops[0] - 8, 5.35, 36))      # 1위 강조 — 만화식 별 반짝
    return "rows", p["kicker"], p["title"], "".join(html), []


def p_window(p: dict) -> tuple:
    img = _img(p["image"])
    frame = ('<div data-a="wipe" data-t0=".2" data-d=".6" style="position:absolute;left:26px;top:140px;width:439px;height:330px;'
             'border:1.5px solid rgba(255,255,255,.8);border-radius:14px;overflow:hidden;background:#050507">'
             '<div style="height:34px;border-bottom:1.5px solid rgba(255,255,255,.8);display:flex;align-items:center;padding:0 14px">'
             '<span style="width:9px;height:9px;border-radius:50%;background:#ff5f57;margin-right:6px"></span>'
             '<span style="width:9px;height:9px;border-radius:50%;background:#febc2e;margin-right:6px"></span>'
             '<span style="width:9px;height:9px;border-radius:50%;background:#28c840"></span>'
             + (f'<span style="margin-left:auto;background:#fff;border-radius:6px;padding:2px 8px;display:inline-flex"><img src="{_img(p["brand_logo"])}" style="height:14px"></span></div>'
                if p.get("brand_logo") else
                f'<span class="m" style="margin-left:auto;font:700 10px Menlo,monospace;color:rgba(255,255,255,.5)">{p.get("tag", "SOURCE")}</span></div>')
             + f'<div data-a="fade" data-t0=".7" data-d=".4" style="height:295px;background:#fbfbfd;display:flex;align-items:center;justify-content:center">'
             f'<img src="{img}" style="max-width:100%;max-height:100%"></div></div>')
    h = [frame,
         f'<div data-a="fade" data-t0="1.2" data-d=".3" class="m" style="position:absolute;left:26px;top:484px;font:700 11px Menlo,monospace;color:rgba(255,255,255,.4);letter-spacing:.08em">{p.get("rest_label", "NEXT")}</div>']
    hl = p.get("hl", 1)
    for i, row in enumerate(p["rest"]):
        r, n, v = row[:3]
        lg = row[3] if len(row) > 3 else ""
        t0 = round(1.35 + i * .2, 2)
        col = "#B59CFF" if i == hl else "#fff"
        h.append(f'<div data-a="slide" data-t0="{t0}" data-d=".45" data-dy="18" style="position:absolute;left:26px;top:{508 + i * 40}px;width:439px;height:38px;border-bottom:1px solid rgba(255,255,255,.14);display:flex;align-items:center;gap:12px;font-weight:700;font-size:14px;color:{col}">'
                 f'<b class="m" style="font:700 14px Menlo,monospace;color:#B59CFF;width:{p.get("rank_w", 24)}px;flex-shrink:0">{r}</b>{_logo(lg)}{n}<i class="m" style="margin-left:auto;font:500 13px Menlo,monospace;color:rgba(255,255,255,.55);font-style:normal">{v}</i></div>')
    h.append(f'<div data-a="glow" data-t0="2.6" style="position:absolute;left:20px;top:{508 + hl * 40 - 3}px;width:451px;height:44px;border:1.5px solid #8B5CF6;border-radius:8px"></div>')
    h.append(_burst(444, 508 + hl * 40 + 6, 2.7, 32))
    if p.get("source"):
        h.append(f'<div data-a="fade" data-t0="2.2" data-d=".4" style="position:absolute;left:26px;top:{508 + len(p["rest"]) * 40 + 10}px;font-size:11px;color:rgba(255,255,255,.32)">{p["source"]}</div>')
    return "window", p["kicker"], p["title"], "".join(h), []


def p_chips(p: dict) -> tuple:
    rows = "".join(
        f'<div class="sp" data-a="slide" data-t0="{round(.5 + i * .3, 2)}" data-d=".6" data-dy="16"><span>{k}</span><b>{v}</b></div>'
        for i, (k, v) in enumerate(p["spec"]))
    pos = [(26, 500), (252, 500), (26, 572), (252, 572)]
    chips = "".join(
        f'<div class="chip" data-a="pop" data-t0="{round(3.0 + i * .3, 2)}" data-d=".7" style="left:{x}px;top:{y}px"><b>{c[0]}</b><span>{c[1]}</span>'
        f'{_logo(c[2] if len(c) > 2 else "", "position:absolute;right:12px;top:10px")}</div>'
        for i, ((x, y), c) in enumerate(zip(pos, p["chips"])))
    body = f"""
    <div style="position:absolute;left:26px;top:140px;width:439px">
      <div data-a="fade" data-t0=".2" data-d=".5" style="font:700 10px Menlo,monospace;color:rgba(255,255,255,.5);letter-spacing:.08em;margin-bottom:6px">{p.get("spec_label", "SPEC SHEET")}</div>
      {rows}
    </div>
    <div style="position:absolute;left:0;right:0;top:330px;height:360px;background:linear-gradient(180deg,rgba(5,5,7,0),rgba(5,5,7,.94) 18%,rgba(5,5,7,.98) 55%,rgba(5,5,7,0))"></div>
    <div data-a="slide" data-key="1" data-t0="1.9" data-d="1.1" data-dy="24" style="position:absolute;left:38px;top:380px;font-weight:800;font-size:30px;line-height:1.3">{p["headline"]}</div>
    {chips}
    <div class="chip" data-a="glow" data-t0="4.2" data-tend="4.9" data-bc="rgba(255,255,255,.4)" style="left:26px;top:500px;background:transparent"></div>
    <div class="chip" data-a="glow" data-t0="4.6" data-tend="5.3" data-bc="rgba(255,255,255,.4)" style="left:252px;top:500px;background:transparent"></div>
    <div class="ln" data-a="flow" data-t0="5.0" data-d="1.0" data-w="227" style="left:132px;top:489px;height:3px;background:repeating-linear-gradient(90deg,#B59CFF 0 6px,transparent 6px 12px)"></div>
    """
    body += _burst(196, 498, 4.2, 34) + _burst(422, 498, 4.6, 34)
    return "chips", p["kicker"], p["title"], body, []


def p_cards(p: dict) -> tuple:
    cols = ["#FF7A92", "#B59CFF", "#8FC1FF", "#7BE8AE"]
    h = []
    for i, it in enumerate(p["items"]):
        title, sub = it[:2]
        lg = it[2] if len(it) > 2 else ""
        top = 160 + i * 92
        t0 = round(.35 + i * .38, 2)
        h.append(
            f'<div data-a="slide" data-t0="{t0}" data-d=".55" data-dy="-26" style="position:absolute;left:26px;top:{top}px;width:439px;height:80px;border-bottom:1px solid rgba(255,255,255,.16)">'
            f'<div class="m" style="position:absolute;left:0;top:14px;font:700 26px Menlo,monospace;color:{cols[i % 4]}">0{i + 1}</div>'
            f'{_logo(lg, "position:absolute;right:40px;top:17px")}'
            f'<div data-a="type" data-t0="{t0 + .25}" data-d=".35" data-txt="{title}" style="position:absolute;left:62px;top:12px;font-weight:800;font-size:17px"></div>'
            f'<div data-a="fade" data-t0="{t0 + .5}" data-d=".3" style="position:absolute;left:62px;top:42px;font-size:12px;color:rgba(255,255,255,.6)">{sub}</div>'
            f'<div data-a="pop" data-key="1" data-t0="{t0 + .7}" data-d=".4" data-s0=".3" style="position:absolute;right:4px;top:18px;width:22px;height:22px;border-radius:6px;background:linear-gradient(135deg,#8B5CF6,#5B2FD1);color:#15101f;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:900">✓</div></div>')
    return "cards", p["kicker"], p["title"], "".join(h), []


PROD = {"rows": p_rows, "window": p_window, "chips": p_chips, "cards": p_cards}


def _anim_end(body: str) -> float:
    import re
    end = 1.0
    for tag in re.findall(r"<[^>]*data-a=[^>]*>", body):
        t0 = re.search(r'data-t0="([\d.]+)"', tag)
        if not t0:
            continue
        d = re.search(r'data-d="([\d.]+)"', tag)
        end = max(end, float(t0.group(1)) + (float(d.group(1)) if d else .7))
        hops = re.search(r'data-hops="([^"]+)"', tag)
        if hops:
            last = hops.group(1).split(",")[-1].split(":")
            end = max(end, float(last[0]) + float(last[2]))
    return end + .3


def _split_markup(text: str) -> tuple:
    """'{표기|발음}' 마크업 → (음성용 텍스트, 화면 표기용 텍스트). 자막은 나레이션과 같은 원문에서 나오므로 어긋나지 않음."""
    import re
    spoken = re.sub(r"\{([^|}]*)\|([^}]*)\}", r"\2", text)
    shown = re.sub(r"\{([^|}]*)\|([^}]*)\}", r"\1", text)
    return spoken, shown


def _auto_caps(shown: str, limit: int = 13) -> list:
    """나레이션 원문을 짧은 구로 자동 분할(문장부호 → 어절 균등 분할)."""
    import re
    out = []
    for piece in re.split(r"(?<=[.?!,])\s+", shown.strip()):
        piece = piece.strip().rstrip(".,")
        if not piece:
            continue
        piece = re.sub(r"(\d만) (\d)", "\\1\u00a0\\2", piece)
        words = piece.split(" ")
        if len(piece) <= limit or len(words) < 2:
            out.append(piece.replace("\u00a0", " "))
            continue
        n = -(-len(piece) // limit)                  # 필요한 조각 수
        target = len(piece) / n
        cur = ""
        for w in words:
            if cur and len(cur) + 1 + len(w) > target * 1.25:
                out.append(cur.replace("\u00a0", " "))
                cur = w
            else:
                cur = (cur + " " + w).strip()
        if cur:
            out.append(cur.replace("\u00a0", " "))
    return out


def build_video(brief_path: str) -> Path:
    """브리프(JSON) → 나레이션(Clova nara -3) 길이에 맞춰 템플릿 모션을 압축/배치 → 장면 이어붙인 mp4"""
    import json
    from playwright.sync_api import sync_playwright
    from .shorts_anim import _clova
    from .shorts_scene import VOICE_CHAR, _voice_envelope
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")

    spec = json.loads(Path(brief_path).read_text(encoding="utf-8"))
    name = Path(brief_path).stem + "-pattern"
    work = OUT / name
    work.mkdir(parents=True, exist_ok=True)
    parts = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for i, sc in enumerate(spec["scenes"]):
            mp3 = work / f"s{i}.mp3"
            spoken, shown = _split_markup(sc["narration"])
            from .shorts_anim import VOICE as _CREW_VOICE
            _v = _CREW_VOICE if spec.get("theme") == "crew" else VOICE_CHAR      # 크루는 매일 메인 목소리(ndain), AI 실전편은 nara
            if not _clova(spoken, _v["speaker"], _v["speed"], mp3):
                raise RuntimeError("클로바 키 없음 — .env 확인")
            speech = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)],
                                          capture_output=True, text=True).stdout.strip())
            _, kicker, title, body, _c = PROD[sc["template"]](sc["params"])
            anim_end = _anim_end(body)
            sp = max(1.0, min(2.6, anim_end / (speech * .9)))     # 모션이 나레이션 안에 끝나도록 템포 자동 조정
            phr = sc.get("caps") or _auto_caps(shown)
            print("   자막:", " | ".join(phr))
            total = sum(len(x) for x in phr)
            t, caps = .12, []
            for j, x in enumerate(phr):
                span = (speech - .2) * len(x) / total
                caps.append((round(t * sp, 3), round((t + span) * sp, 3) if j < len(phr) - 1 else 1e9, x))
                t += span
            wav = work / f"s{i}.wav"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", "16000", str(wav)], check=True)
            env = _voice_envelope(wav, speech)
            env = [[round(x * sp, 3), y] for x, y in env]      # 템플릿 시간축으로 변환
            html = _shell(kicker, title, body, caps, anim_end, env, spec.get("theme", "ai"))
            scene_len = speech + .5
            v = work / f"s{i}.v.mp4"
            enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                                    "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", str(v)],
                                   stdin=subprocess.PIPE)
            pg = b.new_page(viewport={"width": 540, "height": 960}, device_scale_factor=2)
            pg.set_content(html)
            pg.wait_for_timeout(300)
            print("   fit(scale, dy):", pg.evaluate("fit(205, 748)"))
            for f in range(int(scene_len * FPS)):
                pg.evaluate(f"render({f / FPS * sp})")
                enc.stdin.write(pg.screenshot(type="png"))
            pg.close()
            enc.stdin.close()
            enc.wait()
            seg = work / f"s{i}.mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(v), "-i", str(mp3), "-af", "apad", "-t", f"{scene_len:.3f}",
                            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", str(seg)], check=True)
            parts.append(seg)
            print(f"scene {i} {sc['template']}: speech {speech:.1f}s, tempo x{sp:.2f}")
        b.close()
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    out = OUT / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    return out




# ======================================================================
# 크루(일반 유저) 테마 — 뉴모닉 터치(2026-10-20 탐님 선택안) · 오렌지 포인트
# Design 캔버스 "삐빅 실전편 비주얼 스타일 후보"의 Dir2_Neumorph / E2_NodeFlow / E3_Concentric 기반
# ======================================================================

def c_compare(p: dict) -> tuple:
    L, R, B = p["left"], p["right"], p["bar"]
    def card(side, ic, col, t0, key=False):
        return (f'<div class="nu" data-a="pop" {"data-key=1 " if key else ""}data-t0="{t0}" data-d="{.9 if key else .7}" data-s0="{.6 if key else .8}" '
                f'style="flex:1;border-radius:26px;padding:22px 18px;display:flex;flex-direction:column;gap:8px">'
                f'<div class="ni" style="width:42px;height:42px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:19px;font-weight:900;color:{col}">{ic}</div>'
                f'<div style="font-size:20px;font-weight:800">{side["label"]}</div><div style="font-size:14px;color:#827C6D">{side["note"]}</div></div>')
    body = (f'<div style="position:absolute;left:26px;right:100px;top:230px;display:flex;align-items:stretch;gap:14px">'
            f'{card(L, "✕", "#B5634A", .35)}<div data-a="fade" data-t0=".8" data-d=".4" style="align-self:center;font:800 13px Menlo,monospace;color:#A39D8C">VS</div>{card(R, "✓", "#4C8065", .9, True)}</div>'
            f'<div class="nu" data-a="slide" data-t0="1.7" data-d=".7" data-dy="22" style="position:absolute;left:26px;right:100px;top:430px;border-radius:26px;padding:22px 20px">'
            f'<div style="display:flex;justify-content:space-between;font-size:14px;color:#827C6D;margin-bottom:12px"><span>{B["label"]}</span>'
            f'<b data-a="count" data-t0="2.0" data-d="1.0" data-to="{B["value"]}" data-dec="{B.get("dec", 0)}" data-suf="{B.get("unit", "")}" style="color:#3A372E;font-size:17px">0</b></div>'
            f'<div class="ni" style="height:15px;border-radius:9px;overflow:hidden"><div data-a="fill" data-t0="2.0" data-d="1.0" data-pct="{B["pct"]}" style="height:100%;width:0;border-radius:9px;background:linear-gradient(90deg,#F2954B,#E2672A)"></div></div></div>')
    if p.get("source"):
        body += f'<div data-a="fade" data-t0="2.6" data-d=".4" style="position:absolute;left:30px;top:560px;font-size:12px;color:#9B9586">{p["source"]}</div>'
    return "c_compare", p["kicker"], p["title"], body, []


def c_steps(p: dict) -> tuple:
    nodes = p["nodes"]; n = len(nodes)
    gap = (440 - 26 - 80) / (n - 1)
    h = [f'<div data-a="flow" data-t0="{round(.5 + .5 * n * .6, 2)}" data-d="{round(.35 * n, 2)}" data-w="{int(gap * (n - 1))}" '
         f'style="position:absolute;left:{26 + 40}px;top:{352 + 34}px;height:3px;'
         f'background:repeating-linear-gradient(90deg,#C9A082 0 6px,transparent 6px 13px)"></div>']
    for i, nd in enumerate(nodes):
        last = i == n - 1
        t0 = round(.3 + i * .45, 2)
        x = 26 + i * gap
        if last:
            h.append(f'<div data-a="pop" data-key="1" data-t0="{t0 + .3}" data-d="1.0" data-s0=".5" style="position:absolute;left:{x}px;top:352px;width:80px;height:80px;border-radius:50%;'
                     f'background:linear-gradient(145deg,#F2954B,#E2672A);box-shadow:0 6px 16px rgba(226,103,42,.45);display:flex;align-items:center;justify-content:center;'
                     f'text-align:center;font-size:13px;font-weight:800;color:#fff;padding:6px;line-height:1.25">{nd}</div>')
            h.append(f'<div class="nu" data-a="glow" data-t0="{t0 + 1.2}" style="position:absolute;left:{x}px;top:352px;width:80px;height:80px;border-radius:50%;background:transparent"></div>')
        else:
            h.append(f'<div class="nu" data-a="pop" data-t0="{t0}" data-d=".7" style="position:absolute;left:{x}px;top:352px;width:80px;height:80px;border-radius:50%;'
                     f'display:flex;align-items:center;justify-content:center;text-align:center;font-size:13px;font-weight:700;padding:6px;line-height:1.25">{nd}</div>')
        if p.get("steps"):
            h.append(f'<div data-a="fade" data-t0="{t0 + .5}" data-d=".4" class="m" style="position:absolute;left:{x - 4}px;top:446px;width:88px;text-align:center;font-size:11px;color:#9B9586">{p["steps"][i]}</div>')
    if p.get("tag"):
        h.append(f'<div class="nu" data-a="pop" data-t0=".2" data-d=".6" style="position:absolute;left:50%;top:268px;transform-origin:center;margin-left:-90px;width:180px;text-align:center;border-radius:999px;padding:8px 0;font-size:13px;font-weight:700">{p["tag"]}</div>')
    return "c_steps", p["kicker"], p["title"], "".join(h), []


def c_cards(p: dict) -> tuple:
    h = []
    for i, it in enumerate(p["items"]):
        title, sub = it[:2]
        last = i == len(p["items"]) - 1
        t0 = round(.35 + i * .4, 2)
        h.append(
            f'<div class="nu" data-a="slide" {"data-key=1 " if last else ""}data-t0="{t0}" data-d=".65" data-dy="26" style="position:absolute;left:26px;right:100px;top:{205 + i * 108}px;height:92px;border-radius:24px">'
            f'<div class="ni" style="position:absolute;left:18px;top:22px;width:46px;height:46px;border-radius:50%;display:flex;align-items:center;justify-content:center;font:800 17px Menlo,monospace;color:#E2672A">{i + 1}</div>'
            f'<div data-a="type" data-t0="{t0 + .25}" data-d=".4" data-txt="{title}" style="position:absolute;left:82px;top:19px;font-size:18px;font-weight:800"></div>'
            f'<div data-a="fade" data-t0="{t0 + .5}" data-d=".3" style="position:absolute;left:82px;top:50px;font-size:13px;color:#827C6D">{sub}</div>'
            f'<div data-a="pop" data-key="1" data-t0="{t0 + .7}" data-d=".4" data-s0=".3" style="position:absolute;right:20px;top:30px;width:28px;height:28px;border-radius:50%;background:linear-gradient(145deg,#F2954B,#E2672A);color:#fff;display:flex;align-items:center;justify-content:center;font-size:15px;font-weight:900">✓</div></div>')
    return "c_cards", p["kicker"], p["title"], "".join(h), []


def c_stat(p: dict) -> tuple:
    S, Lf, Rt = p["stat"], p["left"], p["right"]
    arrow = lambda x, t0, w: (f'<div data-a="flow" data-t0="{t0}" data-d=".7" data-w="{w}" style="position:absolute;left:{x}px;top:{398}px;height:3px;'
                           f'background:repeating-linear-gradient(90deg,#C9A082 0 6px,transparent 6px 13px)"></div>')
    body = (f'<div class="nu" data-a="pop" data-t0=".3" data-d=".7" style="position:absolute;left:26px;top:365px;width:76px;height:76px;border-radius:50%;display:flex;align-items:center;justify-content:center;text-align:center;font-size:12px;font-weight:700;color:#C4693A;padding:6px">{Lf}</div>'
            f'<div data-a="pop" data-t0="1.3" data-d=".9" data-s0=".3" style="position:absolute;left:138px;top:303px;width:190px;height:190px;border-radius:50%;background:rgba(226,103,42,.12)"></div>'
            f'<div data-a="pop" data-t0="1.1" data-d=".9" data-s0=".3" style="position:absolute;left:163px;top:328px;width:140px;height:140px;border-radius:50%;background:rgba(226,103,42,.22)"></div>'
            f'<div data-a="pop" data-key="1" data-t0=".9" data-d="1.0" data-s0=".3" style="position:absolute;left:188px;top:353px;width:90px;height:90px;border-radius:50%;background:linear-gradient(145deg,#F2954B,#E2672A);box-shadow:0 6px 16px rgba(226,103,42,.45)"></div>'
            f'<div data-a="count" data-t0="1.3" data-d="1.2" data-to="{S["value"]}" data-dec="{S.get("dec", 0)}" data-pre="{S.get("pre", "")}" data-suf="{S.get("unit", "")}" style="position:absolute;left:138px;width:190px;top:384px;text-align:center;font-size:30px;font-weight:900;color:#fff">0</div>'
            f'<div data-a="fade" data-t0="2.0" data-d=".5" style="position:absolute;left:138px;width:190px;top:505px;text-align:center;font-size:14px;font-weight:700;color:#C4693A">{S["label"]}</div>'
            f'{arrow(106, .8, 30)}{arrow(330, 1.0, 32)}'
            f'<div class="nu" data-a="pop" data-t0="1.0" data-d=".7" style="position:absolute;left:364px;top:365px;width:76px;height:76px;border-radius:50%;display:flex;align-items:center;justify-content:center;text-align:center;font-size:12px;font-weight:700;color:#C4693A;padding:6px">{Rt}</div>')
    return "c_stat", p["kicker"], p["title"], body, []


def c_rows(p: dict) -> tuple:
    h = ['<div class="nu" data-a="fade" data-t0=".2" data-d=".5" style="position:absolute;left:26px;right:100px;top:200px;height:%dpx;border-radius:28px"></div>' % (len(p["rows"]) * 86 + 24)]
    for i, (k, v, pct, dec) in enumerate(p["rows"]):
        t0 = round(.5 + i * .16, 2)
        top = 218 + i * 86
        col = "#E2672A" if i == 0 else "#3A372E"
        h.append(
            f'<div data-a="slide" data-t0="{t0}" data-d=".6" data-dy="-30" style="position:absolute;left:46px;right:120px;top:{top}px;height:70px">'
            f'<div data-a="type" data-t0="{t0 + .3}" data-d=".45" data-txt="{k}" style="position:absolute;left:0;top:4px;font-size:16px;font-weight:700"></div>'
            f'<div data-a="count" data-t0="{t0 + .4}" data-d=".9" data-to="{v}" data-dec="{dec}" data-suf="{p.get("unit", "")}" class="m" style="position:absolute;right:0;top:2px;font-size:18px;font-weight:800;color:{col}">0</div>'
            f'<div class="ni" style="position:absolute;left:0;right:0;top:40px;height:13px;border-radius:7px;overflow:hidden">'
            f'<div data-a="fill" data-t0="{t0 + .45}" data-d=".6" data-pct="{pct}" style="height:100%;width:0;border-radius:7px;background:{"linear-gradient(90deg,#F2954B,#E2672A)" if i == 0 else "linear-gradient(90deg,#B9B2A0,#9B9586)"}"></div></div></div>')
    n = len(p["rows"])
    hops = "3.0:0:.01,3.4:1:.16,3.7:2:.14,3.95:3:.13,4.15:4:.12,4.8:0:.55" if n == 5 else "3.0:0:.01,3.5:1:.18,4.1:0:.5"
    tops = ",".join(str(214 + i * 86) for i in range(n))
    h.append(f'<div data-a="hop" data-hops="{hops}" data-tops="{tops}" style="position:absolute;left:36px;right:110px;top:214px;height:78px;border:2px solid #E2672A;border-radius:16px;background:rgba(226,103,42,.06)"></div>')
    return "c_rows", p["kicker"], p["title"], "".join(h), []


PROD_CREW = {"c_compare": c_compare, "c_steps": c_steps, "c_cards": c_cards, "c_stat": c_stat, "c_rows": c_rows}
PROD.update(PROD_CREW)

CREW_DEMO = {
    "c_compare": {"kicker": "생활 AI", "title": "최고 설정이 항상 좋은 건 아니야", "left": {"label": "최고 모드", "note": "토큰 2배 소모"}, "right": {"label": "중간 모드", "note": "품질 거의 동일"}, "bar": {"label": "지능지수", "value": 45, "pct": 100, "unit": "점"}, "source": "출처: ○○ (2026.10)"},
    "c_steps": {"kicker": "생활 AI", "title": "이렇게 바뀌는 거야", "tag": "핵심 4단계", "nodes": ["문의", "접수", "처리", "해결"], "steps": ["STEP 1", "STEP 2", "STEP 3", "STEP 4"]},
    "c_cards": {"kicker": "생활 AI", "title": "한 장 정리", "items": [["항목 제목 1", "한 줄 설명"], ["항목 제목 2", "한 줄 설명"], ["항목 제목 3", "한 줄 설명"], ["항목 제목 4", "한 줄 설명"]]},
    "c_stat": {"kicker": "생활 AI", "title": "이 숫자만 기억해", "stat": {"value": 33, "unit": "%", "label": "작년보다 올랐어"}, "left": "작년", "right": "올해"},
    "c_rows": {"kicker": "생활 AI", "title": "순위로 보면", "unit": "", "rows": [["키워드 A", 29.6, 100, 1], ["키워드 B", 11.9, 42, 1], ["키워드 C", 9.6, 33, 1], ["키워드 D", 8.2, 29, 1], ["키워드 E", 7.8, 27, 1]]},
}
for _n, _f in PROD_CREW.items():
    TEMPLATES[_n] = (lambda f=_f, n=_n: f(CREW_DEMO[n]))
    DURATION[_n] = 6.0
    SPEED[_n] = 1.2
    THEME_OF[_n] = "crew"


# ======================================================================
# 큰 숫자·크기로 말하는 3종 (2026-10-22 레퍼런스 분석: Business Growth / Média Sema / 레몬 파이)
# 채널 공통 함수: p["theme"] = "crew"(뉴모닉·오렌지) | "ai"(다크·보라)
# ======================================================================

def _pal(p: dict) -> dict:
    if p.get("theme") == "ai":
        return dict(txt="#F5F5F7", mut="rgba(245,245,247,.55)", acc="#8B5CF6", acc2="#B59CFF", grey="#3b3550",
                    track="rgba(255,255,255,.10)", dot_off="rgba(255,255,255,.12)", line="rgba(255,255,255,.35)",
                    segs=["#8B5CF6", "#B59CFF", "#5B2FD1", "#8FC1FF", "#7BE8AE"], onacc="#fff")
    return dict(txt="#3A372E", mut="#827C6D", acc="#E2672A", acc2="#F2954B", grey="#B9B2A0",
                track="#E7E4DD", dot_off="#D9D4C6", line="#9B9586",
                segs=["#E2672A", "#F2954B", "#C9A082", "#9B9586", "#6F8FA8"], onacc="#fff")


def b_bars(p: dict) -> tuple:
    """둥근 머리 막대(Business Growth): 값이 곧 높이. 막대가 올라오며 숫자 카운트업, 1개만 강조색."""
    c = _pal(p); items = p["items"]; n = len(items)
    vmax = max(i[1] for i in items); W = 82; gap = (414 - n * W) / (n - 1); base = 640; H = 300
    hi = max(range(n), key=lambda i: items[i][1]) if p.get("hi") is None else p["hi"]
    h = []
    for i, it in enumerate(items):
        lab, v = it[0], it[1]; dec = it[2] if len(it) > 2 else 0
        x = 26 + i * (W + gap); bh = round(H * v / vmax); t0 = round(.4 + i * .28, 2); key = i == hi
        col = c["acc"] if key else c["grey"]
        h.append(f'<div data-a="growv" {"data-key=1 " if key else ""}data-t0="{t0}" data-d="{1.1 if key else .8}" data-h="{bh}" '
                 f'style="position:absolute;left:{x}px;top:{base - bh}px;width:{W}px;height:0;border-radius:{W // 2}px {W // 2}px 0 0;background:{col};overflow:hidden;text-align:center">'
                 f'<div data-a="count" data-t0="{t0 + .2}" data-d="1.0" data-to="{v}" data-dec="{dec}" data-suf="{p.get("unit", "")}" '
                 f'style="margin-top:18px;font:900 {26 if key else 22}px Menlo,monospace;color:{c["onacc"]}">0</div></div>')
        h.append(f'<div data-a="fade" data-t0="{t0 + .5}" data-d=".4" style="position:absolute;left:{x - 6}px;top:{base + 12}px;width:{W + 12}px;text-align:center;font-weight:800;font-size:15px;color:{c["txt"]}">{lab}</div>')
    h.append(f'<div data-a="wipe" data-t0=".2" data-d=".6" style="position:absolute;left:26px;width:414px;top:{base}px;border-top:2px solid {c["line"]}"></div>')
    if p.get("note"):
        h.append(f'<div data-a="fade" data-t0="2.2" data-d=".5" style="position:absolute;left:26px;top:{base + 52}px;font-size:13px;color:{c["mut"]}">{p["note"]}</div>')
    return "b_bars", p["kicker"], p["title"], "".join(h), []


def b_bignum(p: dict) -> tuple:
    """큰 숫자 + 점 100개(Média Sema): 숫자가 화면을 채우고, 점이 차례로 찍히며 비율을 보여줌."""
    c = _pal(p); v = p["value"]; on = int(round(p.get("dots", v)))
    h = [f'<div data-a="count" data-key="1" data-t0=".3" data-d="1.4" data-to="{v}" data-dec="{p.get("dec", 0)}" data-suf="{p.get("unit", "")}" '
         f'style="position:absolute;left:20px;top:215px;font:900 {p.get("fs", 128)}px \'Apple SD Gothic Neo\',sans-serif;letter-spacing:-.03em;color:{c["txt"]};line-height:1">0</div>',
         f'<div data-a="slide" data-t0="1.2" data-d=".6" data-dy="14" style="position:absolute;left:26px;top:{215 + p.get("fs", 128) + 14}px;width:400px;font-size:16px;font-weight:700;color:{c["mut"]};line-height:1.4">{p["label"]}</div>']
    gx, gy = 26, 460
    for k in range(100):
        r, cidx = k // 10, k % 10
        col = c["acc"] if k < on else c["dot_off"]
        t0 = round(1.6 + k * .014, 3)
        h.append(f'<div data-a="pop" data-t0="{t0}" data-d=".35" data-s0=".2" style="position:absolute;left:{gx + cidx * 26}px;top:{gy + r * 26}px;width:18px;height:18px;border-radius:50%;background:{col}"></div>')
    h.append(f'<div data-a="wipe" data-t0="3.2" data-d=".6" style="position:absolute;left:{gx + 270}px;top:{gy + (on // 10) * 26 + 9}px;width:70px;border-top:2px solid {c["line"]}"></div>')
    h.append(f'<div data-a="fade" data-t0="3.6" data-d=".5" style="position:absolute;left:{gx + 346}px;top:{gy + (on // 10) * 26 - 3}px;width:70px;font-size:13px;font-weight:800;color:{c["acc"]};line-height:1.3">{p.get("pointer", "100명 중 " + str(on) + "명")}</div>')
    return "b_bignum", p["kicker"], p["title"], "".join(h), []


def b_split(p: dict) -> tuple:
    """도넛 쪼개기(레몬 파이): 한 덩어리를 비율대로 쓸어내고, 가는 선이 조각에서 퍼센트로 뻗어나감."""
    import math
    c = _pal(p); segs = p["segs"]; tot = sum(s_[1] for s_ in segs)
    cx, cy, R = 230, 440, 112
    seg = ",".join(f'{s_[1]}:{c["segs"][i % len(c["segs"])]}' for i, s_ in enumerate(segs))
    h = [f'<div data-a="sweep" data-t0=".4" data-d="1.4" data-seg="{seg}" style="position:absolute;left:{cx - R}px;top:{cy - R}px;width:{2 * R}px;height:{2 * R}px;border-radius:50%;'
         f'-webkit-mask:radial-gradient(circle,transparent 0 42%,#000 43%);mask:radial-gradient(circle,transparent 0 42%,#000 43%)"></div>',
         f'<div data-a="pop" data-key="1" data-t0="1.5" data-d=".8" data-s0=".4" style="position:absolute;left:{cx - 60}px;top:{cy - 26}px;width:120px;text-align:center;font:800 14px sans-serif;color:{c["txt"]};line-height:1.3">{p.get("center", "")}</div>']
    acc = 0
    for i, (lab, v_) in enumerate(segs):
        mid = (acc + v_ / 2) / tot * 2 * math.pi; acc += v_
        sx, sy = math.sin(mid), -math.cos(mid)
        x0, y0 = cx + sx * (R + 2), cy + sy * (R + 2)
        L = 40
        ang = math.degrees(math.atan2(sy, sx))
        t0 = round(1.5 + i * .25, 2)
        col = c["segs"][i % len(c["segs"])]
        h.append(f'<div data-a="grow" data-t0="{t0}" data-d=".5" data-w="{L}" style="position:absolute;left:{x0:.1f}px;top:{y0:.1f}px;height:0;border-top:1.5px solid {c["line"]};transform-origin:0 0;transform:rotate({ang:.1f}deg)"></div>')
        lx, ly = cx + sx * (R + L + 8), cy + sy * (R + L + 8)
        right = sx >= 0
        h.append(f'<div style="position:absolute;left:{(lx if right else lx - 96):.1f}px;top:{ly - 24:.1f}px;width:96px;text-align:{"left" if right else "right"}">'
                 f'<div data-a="count" data-t0="{t0 + .4}" data-d=".8" data-to="{v_}" data-dec="{p.get("dec", 0)}" data-suf="{p.get("unit", "%")}" style="font:900 28px sans-serif;color:{col};line-height:1.05">0</div>'
                 f'<div data-a="fade" data-t0="{t0 + .5}" data-d=".4" style="font-size:13px;font-weight:700;color:{c["mut"]}">{lab}</div></div>')
    return "b_split", p["kicker"], p["title"], "".join(h), []


PROD.update({"b_bars": b_bars, "b_bignum": b_bignum, "b_split": b_split})
B_DEMO = {
    "b_bars": {"kicker": "생활 AI", "title": "해마다 이만큼 늘었어", "unit": "", "items": [["2023", 12], ["2024", 21], ["2025", 33], ["2026", 48]], "note": "출처: ○○ (단위: 만 명)"},
    "b_bignum": {"kicker": "생활 AI", "title": "이 숫자만 기억해", "value": 33, "unit": "%", "label": "작년보다 올랐어요<br>무 한 개 기준", "pointer": "100개 중<br>33개"},
    "b_split": {"kicker": "생활 AI", "title": "이렇게 나뉘어", "center": "전체<br>100%", "segs": [["첫째 항목", 38], ["둘째 항목", 36], ["셋째 항목", 15], ["넷째 항목", 11]]},
}
for _n, _f in (("b_bars", b_bars), ("b_bignum", b_bignum), ("b_split", b_split)):
    for _th, _pre in (("crew", "c"), ("ai", "a")):
        _name = _pre + _n[1:]
        TEMPLATES[_name] = (lambda f=_f, n=_n, t=_th: f({**B_DEMO[n], "theme": t}))
        DURATION[_name] = 6.0
        SPEED[_name] = 1.1
        THEME_OF[_name] = _th
        PROD[_name] = (lambda p, f=_f, t=_th: f({**p, "theme": t}))

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "video":
        print("video →", build_video(sys.argv[2]))
    else:
        names = list(TEMPLATES) if len(sys.argv) < 2 or sys.argv[1] == "all" else sys.argv[1:]
        for n in names:
            print(n, "→", render(n))
