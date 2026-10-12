"""콩트 숏폼: 로봇 둘이 화면 가운데서 티격태격하며 정보를 전한다 (센 버전 포맷).

카드 슬라이드(v2)와 다른 점
  - 로봇이 화면 주인공. 말하는 쪽은 앞으로 튀어나오고, 듣는 쪽은 리액션(!, ?, 💢, …)
  - 상단 밈 자막을 쾅 박고(흔들림·번쩍·확대), 도장("공짜?!")을 찍는다
  - 레코드 긁기·쿵·삑(땡)·빵빠레·실패 트롬본 같은 효과음과 8비트 배경음악을 직접 합성 (외부 음원 없음)
  - 목소리는 로봇마다 다른 클로바 화자(shorts_anim.CHARS)
장면표: "beats" 배열. 한 비트 = 한 마디
  {"who": "ai", "say": "말", "text": "밈 자막 **강조**", "fx": ["shake","flash","zoom","speed","gray","confetti","glare"],
   "sfx": ["boom","scratch","ding","buzzer","fail","whoosh","tada"], "stamp": "공짜?!", "act": "jump|shake|droop|lean",
   "react": {"sym": "!|?|...|anger|sweat", "act": "jump|shake|droop"}, "hold": 1.2, "speed": "-3", "end": true}
사용: python -m radar skit briefs/shorts/파일.json → out/shorts/파일-skit.mp4
"""
import html
import json
import re
import subprocess
from pathlib import Path

import numpy as np

from .shorts import OUT, W, H, _run
from .shorts_anim import BOT, CHARS, SR, _clova

FPS = 30
GAP = 0.1                 # 마디 사이 틈 — 숏폼은 숨 쉴 틈 없이
SPEED = "-3"              # 콩트는 기본보다 빠르게
NAMES = {"ai": "삐빅", "prop": "위잉", "tv": "치직", "can": "딸깍"}
PRE = {"scratch": 0.42, "whoosh": 0.12}   # 효과음이 먼저 나고 말이 이어지는 경우(초)


# ── 효과음·배경음악 합성 ─────────────────────────────────────────────
def _env(n, a=0.004, d=None):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a)
    return e * (np.exp(-t / d) if d else 1)


def _sfx(kind: str) -> np.ndarray:
    rng = np.random.default_rng(len(kind))
    t = lambda d: np.arange(int(SR * d)) / SR
    if kind == "boom":        # 쿵: 내려가는 저음 + 짧은 잡음
        x = t(0.55); f = 110 * np.exp(-x * 5) + 38
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 6) + rng.normal(0, 1, x.size) * np.exp(-x * 40) * 0.5
        return s * 0.9
    if kind == "scratch":     # 레코드 긁기: 잡음 필터를 앞뒤로 흔든다
        x = t(0.38); n = rng.normal(0, 1, x.size)
        sweep = 0.5 + 0.5 * np.sin(2 * np.pi * 7 * x)
        out = np.zeros_like(n); y = 0.0
        for i in range(n.size):
            a = 0.02 + 0.35 * sweep[i]; y += a * (n[i] - y); out[i] = y
        return out / np.abs(out).max() * 0.8 * np.minimum(1, (0.38 - x) / 0.05)
    if kind == "ding":        # 땡! 정답
        x = t(0.7)
        return (np.sin(2 * np.pi * 1568 * x) + 0.5 * np.sin(2 * np.pi * 2349 * x)) * np.exp(-x * 5) * 0.45
    if kind == "buzzer":      # 삐- 오답
        x = t(0.45)
        return np.sign(np.sin(2 * np.pi * 140 * x)) * 0.25 * _env(x.size, 0.005) * np.minimum(1, (0.45 - x) / 0.04)
    if kind == "fail":        # 실패 트롬본: 와- 와- 와- 와아~
        parts = []
        for k, (f, d) in enumerate([(392, 0.3), (370, 0.3), (349, 0.3), (330, 0.9)]):
            x = t(d); vib = 1 + (0.03 * np.sin(2 * np.pi * 6 * x) if k == 3 else 0)
            ph = 2 * np.pi * np.cumsum(f * vib) / SR
            saw = 2 * ((ph / (2 * np.pi)) % 1) - 1
            parts.append(saw * 0.22 * _env(x.size, 0.02) * np.minimum(1, (d - x) / 0.06))
        return np.concatenate(parts)
    if kind == "whoosh":      # 슉
        x = t(0.3); n = rng.normal(0, 1, x.size)
        return n * np.sin(np.pi * x / 0.3) ** 2 * 0.35
    if kind == "tada":        # 빵빠레
        notes = [(523, 0.1), (659, 0.1), (784, 0.1), (1047, 0.45)]
        parts = []
        for f, d in notes:
            x = t(d); ph = 2 * np.pi * f * x
            parts.append((np.sign(np.sin(ph)) * 0.18 + np.sin(2 * ph) * 0.1) * _env(x.size, 0.005, d))
        return np.concatenate(parts)
    if kind == "punch":       # 퍽
        x = t(0.22); n = rng.normal(0, 1, x.size)
        return (np.sin(2 * np.pi * 70 * x) * 0.9 + n * 0.6) * np.exp(-x * 22)
    if kind == "bell":        # 땡~ 라운드 종
        x = t(1.2)
        return sum(np.sin(2 * np.pi * f * x) * a for f, a in ((880, .4), (1320, .25), (2200, .15))) * np.exp(-x * 3)
    if kind == "tick":        # 째깍
        x = t(0.08)
        return np.sin(2 * np.pi * 1800 * x) * np.exp(-x * 60) * 0.6
    if kind == "cheer":       # 와아 — 걸러낸 잡음이 부풀었다 가라앉음
        x = t(1.6); n = rng.normal(0, 1, x.size)
        out = np.zeros_like(n); y = 0.0
        for i in range(n.size):
            y += 0.12 * (n[i] - y); out[i] = y
        return out / np.abs(out).max() * 0.5 * np.sin(np.pi * x / 1.6) ** 0.7
    raise ValueError(kind)


def _bgm(total: float, bpm: int = 132) -> np.ndarray:
    """8비트 배경음악: 킥·하이햇·사각파 베이스 아르페지오 반복"""
    n = int(SR * total); out = np.zeros(n); beat = 60 / bpm
    kick = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-np.arange(int(SR * 0.18)) / SR * 25) + 45) / SR) * np.exp(-np.arange(int(SR * 0.18)) / SR * 18)
    hat = np.random.default_rng(1).normal(0, 1, int(SR * 0.03)) * np.exp(-np.arange(int(SR * 0.03)) / SR * 120) * 0.25
    roots = [110, 110, 87.3, 98]   # A A F G
    k = 0
    while k * beat < total:
        i = int(k * beat * SR)
        seg = kick[: max(0, min(kick.size, n - i))]; out[i:i + seg.size] += seg * 0.55
        j = int((k + 0.5) * beat * SR)
        if j < n:
            seg = hat[: min(hat.size, n - j)]; out[j:j + seg.size] += seg
        root = roots[(k // 4) % 4]
        for s, mul in enumerate([1, 2, 1.5, 2]):          # 8분음표 아르페지오
            a = int((k + s / 4) * beat * SR); d = int(beat / 4 * SR * 0.9)
            if a >= n:
                break
            x = np.arange(min(d, n - a)) / SR
            out[a:a + x.size] += np.sign(np.sin(2 * np.pi * root * mul * x)) * 0.07 * np.exp(-x * 9)
        k += 1
    return out


def _smooth(x: np.ndarray, w: int) -> np.ndarray:
    c = np.concatenate([[0.0], np.cumsum(x)]); h = w // 2
    i = np.arange(x.size); a = np.clip(i - h, 0, x.size); b = np.clip(i + h, 0, x.size)
    return (c[b] - c[a]) / np.maximum(1, b - a)


def _decode(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


# ── 화면 ────────────────────────────────────────────────────────────
def _fmt(s: str) -> str:
    s = html.escape(s).replace("\n", "<br>")
    return re.sub(r"\*\*(.+?)\*\*", r"<mark>\1</mark>", s)


CSS = """
*{box-sizing:border-box;margin:0}
body{width:1080px;height:1920px;overflow:hidden;background:#000;font-family:"Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all}
#world{position:absolute;inset:0;transform-origin:540px 1300px}
#bg,#fx{position:absolute;left:0;top:0;width:1080px;height:1920px}
#fx{z-index:5}#meme{z-index:4}#stamp{z-index:5}#sub{z-index:6}#flash{z-index:9}
#bg{image-rendering:pixelated}
.bot{position:absolute;width:448px;height:476px;image-rendering:pixelated;transform-origin:50% 100%}
#meme{position:absolute;left:40px;right:40px;top:330px;height:720px;display:flex;align-items:center;justify-content:center;text-align:center;
 font-weight:900;font-size:164px;line-height:1.12;letter-spacing:-4px;color:#fff;-webkit-text-stroke:16px #000;paint-order:stroke fill;text-wrap:balance}
#meme mark{background:none;color:#ffe03a}
#meme.long{font-size:118px}
#stamp{position:absolute;right:60px;top:190px;padding:14px 34px;border:12px solid #ff2d55;border-radius:22px;color:#ff2d55;
 font-weight:900;font-size:110px;letter-spacing:-3px;opacity:0;background:rgba(255,255,255,.92)}
#sub{position:absolute;left:60px;right:60px;top:1630px;min-height:150px;background:rgba(0,0,0,.72);border-radius:30px;padding:26px 34px;
 font-size:50px;font-weight:700;line-height:1.35;color:#fff}
#sub b{display:inline-block;font-size:36px;font-weight:900;padding:4px 16px;border-radius:12px;margin-right:16px;vertical-align:4px;color:#111}
#sub:empty{display:none}
body.quiz #stamp{top:610px;right:50px}body.quiz #meme{top:150px;height:520px;font-size:124px}body.quiz #meme.long{font-size:100px}
#hud{position:absolute;left:40px;right:40px;top:70px;display:none;z-index:7}
body.fight #hud{display:block}
#hud .row{display:flex;justify-content:space-between;align-items:center;gap:20px}
#hud .bar{flex:1;height:58px;background:#3a0d14;border:8px solid #000;position:relative;overflow:hidden}
#hud .bar i{position:absolute;top:0;bottom:0;background:linear-gradient(#ffe03a,#ff9f1c)}
#hud .bar.l i{right:0}#hud .bar.r i{left:0}
#hud .vs{font-weight:900;font-size:64px;color:#fff;-webkit-text-stroke:10px #000;paint-order:stroke fill}
#hud .nm{display:flex;justify-content:space-between;margin-top:14px;font-weight:900;font-size:50px;color:#fff;-webkit-text-stroke:9px #000;paint-order:stroke fill}
#opts{position:absolute;left:70px;right:70px;top:700px;display:none;flex-direction:column;gap:22px;z-index:4}
body.quiz #opts{display:flex}
#opts div{background:#fff;color:#111;border:10px solid #000;border-radius:28px;padding:18px 34px;font-weight:900;font-size:72px;opacity:0;position:relative}
#opts div b{display:inline-block;width:86px;color:#ff2d55}
#opts div.pick{border-color:#ffe03a;box-shadow:0 0 0 10px #ffe03a}
#opts div.right{background:#3ddc84}
#opts div.wrong{background:#888;text-decoration:line-through;text-decoration-thickness:10px}
#count{position:absolute;left:0;right:0;top:600px;text-align:center;font-weight:900;font-size:520px;color:#ffe03a;-webkit-text-stroke:24px #000;
 paint-order:stroke fill;opacity:0;z-index:8}
#src{position:absolute;left:60px;bottom:40px;font-size:28px;color:rgba(255,255,255,.55)}
#flash{position:absolute;inset:0;background:#fff;opacity:0;pointer-events:none}
"""

JS = r"""(() => {
const BEATS = %BEATS%, CHARS = %CHARS%, BASE = %BASE%, L = %LEFT%, R = %RIGHT%;
const COL0 = {k:'#4a5a70', w:'#e8eef5', d:'#0f2233', e:'#5ae0ff', m:'#5ae0ff', s:'#9fb0c3', c:'#ff7a6b', a:'#ffd166', A:'#7a6a3a', x:'#7ec8ff', n:'#2b4a7a', p:'#ff8fb1', g:'#7bd88f', y:'#ffd166', B:'#05070a'};
const POS = {[L]: 285, [R]: 795}, FOOT = 1580, PX = 28, BW = 448, BH = 476, MODE = %MODE%, OFF = {};
document.body.className = MODE;
const world = document.getElementById('world'), meme = document.getElementById('meme'), stamp = document.getElementById('stamp');
const sub = document.getElementById('sub'), flash = document.getElementById('flash');
const bg = document.getElementById('bg').getContext('2d'), fx = document.getElementById('fx').getContext('2d');
const bots = {};
for (const who of [L, R]) {
  const cv = document.createElement('canvas'); cv.width = 16; cv.height = 17; cv.className = 'bot';
  world.insertBefore(cv, document.getElementById('fx')); bots[who] = cv;
}
const hash = (a, b) => { const x = Math.sin(a * 12.9898 + b * 78.233) * 43758.5453; return x - Math.floor(x); };
const ease = x => 1 - Math.pow(1 - Math.min(Math.max(x, 0), 1), 3);
const has = (b, k) => (b.fx || []).includes(k);
let shown = -1;

function mouthCells(ch) {          // 입: 그림의 m 칸(없으면 얼굴 가운데), 다물면 왼쪽 옆 칸 색으로
  const out = []; ch.grid.forEach((r, y) => [...r].forEach((c, x) => { if (c === 'm') out.push([x, y]); }));
  const cells = out.length ? out : [[7, 8], [8, 8]], [x0, y0] = cells[0];
  return {cells, shut: ch.grid[y0][x0 - 1]};
}
const MOUTH = {}; for (const w of [L, R]) MOUTH[w] = mouthCells(CHARS[w]);

function drawBot(who, t, b, speaking, react) {
  const ch = CHARS[who], col = Object.assign({}, COL0, ch.pal), grid = ch.grid.map(r => r.split(''));
  const act = speaking ? (b.act || 'talk') : ((react && react.act) || 'idle');
  const u = t - b.t0;
  const open = speaking && t > b.v0 && t < b.v1 && hash(Math.floor(t * 11), who.length) > 0.3;
  for (const [x, y] of MOUTH[who].cells) grid[y][x] = open ? 'm' : MOUTH[who].shut;
  const droop = act === 'droop';
  if (droop) for (let y = 0; y < 3; y++) for (let x = 0; x < 16; x++) if (grid[y][x] !== '.') grid[y][x] = 'k';
  const g = bots[who].getContext('2d'); g.clearRect(0, 0, 16, 17);
  grid.forEach((row, y) => row.forEach((c, x) => { if (c !== '.') { g.fillStyle = col[c] || '#fff'; g.fillRect(x, y, 1, 1); } }));
  // 몸짓
  let dx = 0, dy = 0, sx = 1, sy = 1, rot = 0;
  if (speaking) { sx = sy = 1.12; dy = -Math.abs(Math.sin(t * 9)) * 14; }
  else { sx = sy = 0.92; dy = Math.sin(t * 3 + who.length) * 4; }
  if (act === 'jump') dy -= Math.max(0, Math.sin(Math.min(u, 0.5) / 0.5 * Math.PI)) * 120;
  if (act === 'shake' && u < 0.9) { dx += (hash(Math.floor(t * 40), 3) - 0.5) * 40; rot = (hash(Math.floor(t * 40), 5) - 0.5) * 10; }
  if (act === 'lean') rot = (who === L ? 1 : -1) * 8 * ease(u / 0.2);
  if (droop) { sy *= 0.82; sx *= 1.06; dy += 10; }
  const o = OFF[who] || {}; dx += o.dx || 0; dy += o.dy || 0; rot += o.rot || 0;
  const el = bots[who], h = BH * sy;
  el.style.left = (POS[who] - BW / 2) + 'px'; el.style.top = (FOOT - BH) + 'px';
  el.style.transform = `translate(${dx}px, ${dy}px) rotate(${rot}deg) scale(${sx}, ${sy})`;
  el.style.filter = o.filter || (speaking || react || MODE === 'fight' ? 'none' : 'brightness(.72)');
  el.style.zIndex = speaking ? 3 : 2;
  return {x: POS[who] + dx, top: FOOT - h + dy};
}

// 머리 위 기호: 픽셀로 직접 그린다
const SYM = {
  '!': ['xx', 'xx', 'xx', 'xx', '..', 'xx'],
  '?': ['.xxx.', 'x...x', '...x.', '..x..', '.....', '..x..'],
  '...': ['x.x.x'],
  anger: ['x.x...x.x', '.xx...xx.', '.........', '.xx...xx.', 'x.x...x.x'],
  sweat: ['.x.', 'xxx', 'xxx', '.x.'],
};
function drawSym(sym, x, top, t, color) {
  const rows = SYM[sym]; if (!rows) return;
  const s = 14, w = rows[0].length * s, bob = Math.sin(t * 10) * 6;
  const ox = sym === 'sweat' ? x + 190 : x - w / 2, oy = sym === 'sweat' ? top + 60 + (t * 120 % 60) : top - rows.length * s - 40 + bob;
  rows.forEach((r, y) => [...r].forEach((c, i) => { if (c === 'x') {
    fx.fillStyle = '#000'; fx.fillRect(ox + i * s - 4, oy + y * s - 4, s + 8, s + 8); } }));
  rows.forEach((r, y) => [...r].forEach((c, i) => { if (c === 'x') { fx.fillStyle = color; fx.fillRect(ox + i * s, oy + y * s, s, s); } }));
}

function background(t, b) {
  const u = t - b.t0;
  bg.fillStyle = has(b, 'gray') ? '#2a2a2e' : (b.bg || BASE); bg.fillRect(0, 0, 1080, 1920);
  // 바닥 픽셀 체크무늬
  for (let y = 1580; y < 1920; y += 40) for (let x = 0; x < 1080; x += 40)
    if (((x + y) / 40) % 2 === 0) { bg.fillStyle = 'rgba(255,255,255,.06)'; bg.fillRect(x, y, 40, 40); }
  bg.fillStyle = 'rgba(0,0,0,.35)'; bg.fillRect(0, 1580, 1080, 8);
  if (has(b, 'speed')) {      // 집중선
    bg.save(); bg.translate(540, 700);
    for (let i = 0; i < 48; i++) {
      const a = i / 48 * Math.PI * 2 + Math.floor(t * 12) * 0.07, w = 0.025 + hash(i, 7) * 0.03;
      bg.fillStyle = i % 2 ? 'rgba(255,224,58,.55)' : 'rgba(255,255,255,.18)';
      bg.beginPath(); bg.moveTo(Math.cos(a) * 260, Math.sin(a) * 260);
      bg.lineTo(Math.cos(a - w) * 1500, Math.sin(a - w) * 1500); bg.lineTo(Math.cos(a + w) * 1500, Math.sin(a + w) * 1500); bg.fill();
    }
    bg.restore();
  }
}

function confetti(t, b) {
  const u = t - b.t0; if (u < 0 || u > 2.2) return;
  for (let i = 0; i < 90; i++) {
    const x = hash(i, 1) * 1080 + Math.sin(u * 3 + i) * 30, y = -40 + u * (500 + hash(i, 2) * 700) - hash(i, 3) * 300;
    fx.fillStyle = ['#ffe03a', '#ff2d55', '#5ae0ff', '#7bd88f', '#ff8fb1'][i % 5]; fx.fillRect(Math.round(x / 6) * 6, Math.round(y / 6) * 6, 18, 18);
  }
}

window.render = (t) => {
  let k = BEATS.findIndex(b => t < b.t1); if (k < 0) k = BEATS.length - 1;
  const b = BEATS[k], u = t - b.t0;
  if (k !== shown) {
    meme.innerHTML = `<div>${b.html}</div>`; meme.className = b.long ? 'long' : '';
    meme.style.color = b.ko ? '#ff2d55' : '';
    if (b.quiz && b.quiz.opts) document.getElementById('opts').innerHTML = b.quiz.opts.map((x, i) => `<div><b>${'ABC'[i]}</b>${x}</div>`).join('');
    stamp.textContent = b.stamp || '';
    sub.innerHTML = b.say ? `<b style="background:${b.color}">${b.name}</b>${b.sayh}` : '';
    shown = k;
  }
  background(t, b);
  fx.clearRect(0, 0, 1080, 1920);
  // 격투: 때리는 쪽이 돌진, 맞는 쪽이 번쩍·밀려남, K.O.는 쓰러짐
  for (const w of [L, R]) OFF[w] = {};
  let spark = null;
  if (b.hit) {
    const at = b.hit === 'L' ? L : R, tg = at === L ? R : L, dir = at === L ? 1 : -1;
    if (u > 0.05 && u < 0.4) OFF[at].dx = dir * 230 * Math.sin(Math.PI * (u - 0.05) / 0.35);
    if (u > 0.22 && u < 0.8) { OFF[tg].dx = dir * 90 * (1 - (u - 0.22) / 0.58); OFF[tg].rot = dir * 12 * (1 - (u - 0.22) / 0.58);
      if (Math.floor(u * 20) % 2 === 0) OFF[tg].filter = 'brightness(2.4) saturate(0)'; }
    if (u > 0.2 && u < 0.5) spark = {x: POS[tg] - dir * 80, y: FOOT - 300, s: ease((u - 0.2) / 0.1)};
  }
  if (b.ko) {
    const lo = b.ko === 'L' ? L : R, dir = lo === L ? -1 : 1, p = ease((u - 0.15) / 0.45);
    OFF[lo] = {dx: dir * 140 * p, dy: 40 * p, rot: dir * 90 * p, filter: 'grayscale(.7)'};
  }
  const onstage = b.who === L || b.who === R, spk = onstage ? b.who : L, other = spk === L ? R : L;
  const p1 = drawBot(spk, t, b, onstage && !b.silent, onstage && b.silent ? {act: b.act || 'idle'} : (onstage ? null : (b.react && b.react.who === spk ? b.react : {act: 'idle'})));
  const p2 = drawBot(other, t, b, false, b.react || (onstage ? null : {act: 'idle'}));
  if (spark) {        // 퍽! 픽셀 별
    const r = 70 + 90 * spark.s;
    for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2, rr = i % 2 ? r : r * 0.45;
      fx.fillStyle = i % 2 ? '#ffe03a' : '#fff'; fx.fillRect(Math.round((spark.x + Math.cos(a) * rr) / 14) * 14, Math.round((spark.y + Math.sin(a) * rr) / 14) * 14, 28, 28); }
    fx.fillStyle = '#ff2d55'; fx.font = '900 110px "Apple SD Gothic Neo"'; fx.strokeStyle = '#000'; fx.lineWidth = 14;
    fx.strokeText('퍽!', spark.x - 70, spark.y - r - 10); fx.fillText('퍽!', spark.x - 70, spark.y - r - 10);
  }
  if (MODE === 'fight') {
    const hp = b.hp_from.map((h0, i) => h0 + (b.hp[i] - h0) * ease((u - 0.25) / 0.4));
    document.querySelector('#hud .bar.l i').style.width = hp[0] + '%';
    document.querySelector('#hud .bar.r i').style.width = hp[1] + '%';
  }
  if (MODE === 'quiz') {
    const q = b.quiz || {}, els = [...document.querySelectorAll('#opts div')];
    els.forEach((el, i) => {
      el.style.opacity = q.hide ? 0 : q.opts ? Math.min(1, Math.max(0, (u - 0.1 - i * 0.12) / 0.1)) * (b.quiz_new ? 1 : 0) + (b.quiz_new ? 0 : 1) : 0;
      el.className = (q.pick === i ? 'pick ' : '') + (q.reveal && u > 0.15 ? (q.reveal.includes(i) ? 'right' : 'wrong') : '');
      const sc = q.reveal && q.reveal.includes(i) && u > 0.15 ? 1 + 0.08 * (1 - ease((u - 0.15) / 0.25)) : 1;
      el.style.transform = `scale(${sc})`;
    });
  }
  const cnt = document.getElementById('count');
  if (b.count && u < b.count) { const s = Math.floor(u), f = u - s; cnt.textContent = b.count - s;
    cnt.style.opacity = 1; cnt.style.transform = `scale(${1.4 - 0.4 * ease(f / 0.2)})`; } else cnt.style.opacity = 0;
  if (b.react && b.react.sym) drawSym(b.react.sym, p2.x, p2.top, t, b.react.sym === 'anger' ? '#ff2d55' : '#ffe03a');
  if (b.sym) drawSym(b.sym, p1.x, p1.top, t, '#ffffff');
  if (has(b, 'confetti')) confetti(t, b);
  if (has(b, 'glare') && u > 0.15 && u < 0.7) {   // 안경 번쩍
    const gx = p1.x - 190 + (u - 0.15) / 0.55 * 380;
    fx.fillStyle = 'rgba(255,255,255,.9)'; fx.beginPath(); fx.moveTo(gx, p1.top + 110); fx.lineTo(gx + 50, p1.top + 110);
    fx.lineTo(gx - 25, p1.top + 290); fx.lineTo(gx - 75, p1.top + 290); fx.fill();
  }
  // 밈 자막: 쾅 박히기
  const cold = k === 0 && u < 0.1;
  const slam = cold ? 1 : 1 + 0.35 * (1 - ease(u / 0.14));
  meme.style.transform = `scale(${slam}) rotate(${(1 - ease(u / 0.14)) * -3}deg)`;
  // 도장
  const su = u - 0.18;
  stamp.style.opacity = b.stamp && su > 0 ? 1 : 0;
  stamp.style.transform = `rotate(-12deg) scale(${1 + 1.2 * (1 - ease(su / 0.12))})`;
  // 화면 흔들림·확대·번쩍
  let wx = 0, wy = 0, ws = 1;
  if (has(b, 'shake') && u < 0.5) { const a = 26 * (1 - u / 0.5); wx = (hash(Math.floor(t * 60), 1) - 0.5) * 2 * a; wy = (hash(Math.floor(t * 60), 2) - 0.5) * 2 * a; }
  if (has(b, 'zoom')) ws = 1 + 0.12 * (1 - ease(u / 0.35)) + 0.04;
  world.style.transform = `translate(${wx}px, ${wy}px) scale(${ws})`;
  world.style.transformOrigin = `${POS[spk]}px 1300px`;
  world.style.filter = has(b, 'gray') ? 'grayscale(1) brightness(.85)' : 'none';
  const fu = k === 0 ? u - 0.1 : u;
  flash.style.opacity = has(b, 'flash') && fu > 0 && fu < 0.16 ? 0.85 * (1 - fu / 0.16) : 0;
};
})();"""


def render(spec_path: str) -> Path:
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    name = Path(spec_path).stem + "-skit"
    work = OUT / name
    work.mkdir(parents=True, exist_ok=True)
    left, right = spec.get("left", "ai"), spec.get("right", "can")
    chars = {w: {**CHARS[w], "grid": BOT if w == "ai" else CHARS[w]["grid"]} for w in (left, right)}

    # 1) 마디마다 목소리 → 길이 확정
    beats, t, voice_parts, sfx_parts, mute = [], 0.0, [], [], []
    for i, b in enumerate(spec["beats"]):
        pre = max([PRE.get(s, 0.0) for s in b.get("sfx", [])] + [0.0])
        if b.get("count"):
            b = {**b, "hold": max(b.get("hold", 0), b["count"] + 0.15)}
        v = CHARS[b["who"]].get("voice", {})
        speaker = v.get("speaker", "ndain")
        extra = {k: str(v[k]) for k in ("alpha", "pitch") if k in v}
        speech, sig = 0.0, None
        if b.get("say"):
            mp3 = work / f"b{i}.mp3"
            if not _clova(b["say"].replace("**", ""), speaker, b.get("speed", SPEED), mp3, extra):
                raise RuntimeError("클로바 키 없음 — .env 확인")
            sig = _decode(mp3); speech = sig.size / SR
        dur = pre + speech + GAP if speech else b.get("hold", 1.0)
        dur = max(dur, b.get("hold", 0.0))
        v0 = t + pre
        if sig is not None:
            voice_parts.append((v0, sig))
        for s in b.get("sfx", []):
            kind, _, off = s.partition("@")
            sfx_parts.append((t + float(off or 0), _sfx(kind), kind))
        for j in range(b.get("count", 0)):
            sfx_parts.append((t + j, _sfx("tick"), "tick"))
        if b.get("mute_bgm") or "scratch" in b.get("sfx", []) or "gray" in b.get("fx", []):
            mute.append((t, t + dur))
        c = CHARS[b["who"]]["pal"].get("M") or CHARS[b["who"]]["pal"].get("o") or CHARS[b["who"]]["pal"].get("a") or "#5ae0ff"
        hp_from = beats[-1]["hp"] if beats else [100, 100]
        quiz = b.get("quiz") or (beats[-1].get("quiz") if beats else None)
        quiz_new = bool(b.get("quiz", {}).get("opts"))
        if quiz and not b.get("quiz") and beats:      # 퀴즈 보기는 다음 마디에도 남겨 둔다(선택·정답 표시만 갱신), 숨겼으면 계속 숨김
            quiz = {"opts": quiz.get("opts"), **({"hide": True} if quiz.get("hide") else {})}
        elif b.get("quiz") and not b["quiz"].get("opts") and beats and beats[-1].get("quiz"):
            quiz = {**beats[-1]["quiz"], **b["quiz"]}
        beats.append({**b, "hp": b.get("hp", hp_from), "hp_from": hp_from, "quiz": quiz, "quiz_new": quiz_new, "t0": round(t, 3), "t1": round(t + dur, 3), "v0": round(v0, 3), "v1": round(v0 + speech, 3),
                      "silent": not speech, "html": _fmt(b.get("text", "")), "long": len(b.get("text", "")) > 16,
                      "sayh": _fmt(b.get("say", "")), "name": NAMES[b["who"]], "color": c})
        t += dur
    total = t + 0.3

    # 2) 오디오: 목소리 + 효과음 + 배경음악(말할 때 낮추고, 긁기·회색 장면에선 끔)
    n = int(SR * total)
    vo, fxa = np.zeros(n), np.zeros(n)
    for at, s in voice_parts:
        i = int(at * SR); k = min(s.size, n - i); vo[i:i + k] += s[:k]
    for at, s, kind in sfx_parts:
        i = int(at * SR); k = min(s.size, n - i); fxa[i:i + k] += s[:k] * (0.9 if kind in ("scratch", "boom") else 0.7)
    music = _bgm(total) * 0.9
    gain = np.full(n, 1.0)
    talk = _smooth((np.abs(vo) > 0.02).astype(float), int(SR * 0.15))
    gain -= 0.55 * np.clip(talk * 3, 0, 1)
    for a, b2 in mute:
        gain[int(a * SR):int(b2 * SR)] = 0.0
    gain = _smooth(gain, int(SR * 0.03))
    mix = vo * 1.0 + fxa + music * gain
    mix /= max(1e-9, np.abs(mix).max()) / 0.95
    wav = work / "mix.wav"
    import wave
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())

    # 3) 화면
    base = spec.get("bg", "#1b2140")
    js = (JS.replace("%BEATS%", json.dumps(beats, ensure_ascii=False)).replace("%CHARS%", json.dumps(chars, ensure_ascii=False))
          .replace("%BASE%", json.dumps(base)).replace("%MODE%", json.dumps(spec.get("mode", "skit"))).replace("%LEFT%", json.dumps(left)).replace("%RIGHT%", json.dumps(right)))
    page = (f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body><div id='world'>"
            f"<canvas id='bg' width='1080' height='1920'></canvas><div id='meme'></div><div id='stamp'></div>"
            f"<div id='opts'></div><div id='count'></div>"
            f"<canvas id='fx' width='1080' height='1920'></canvas><div id='sub'></div><div id='flash'></div></div>"
            f"<div id='hud'><div class='row'><div class='bar l'><i></i></div><span class='vs'>VS</span><div class='bar r'><i></i></div></div>"
            f"<div class='nm'><span>{html.escape(spec.get('names', ['', ''])[0])}</span><span>{html.escape(spec.get('names', ['', ''])[1])}</span></div></div>"
            f"<div id='src'>출처는 설명란에</div><script>{js}</script></body></html>")
    from playwright.sync_api import sync_playwright
    silent = work / "video.mp4"
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": W, "height": H})
        pg.set_content(page)
        enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(silent)],
                               stdin=subprocess.PIPE)
        for k in range(int(total * FPS)):
            pg.evaluate(f"render({k / FPS})")
            if k in (0, int(FPS * 1.0)) or k % int(FPS * 3) == 0:
                pg.screenshot(path=str(work / f"preview_{k:04d}.png"))
            enc.stdin.write(pg.screenshot(type="jpeg", quality=92))
        enc.stdin.close()
        if enc.wait() != 0:
            raise RuntimeError("인코딩 실패")
        br.close()
    final = OUT / f"{name}.mp4"
    _run(["ffmpeg", "-y", "-i", str(silent), "-i", str(wav), "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
          "-c:a", "aac", "-b:a", "160k", "-ar", str(SR), "-shortest", str(final)])
    return final
