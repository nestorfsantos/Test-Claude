// La tarea del billón de dólares — motor de render 1080×1920 @30fps
// Uso: node src/render.js --from 0 --to 2700 > raw.rgba   |   node src/render.js --still 12.5 out.png
'use strict';
const path = require('path');
const fs = require('fs');
const { createCanvas, GlobalFonts } = require('@napi-rs/canvas');

const ROOT = path.resolve(__dirname, '..');
const F = (n) => path.join(ROOT, 'fonts', n);
GlobalFonts.registerFromPath(F('Inter-Regular.otf'), 'InterR');
GlobalFonts.registerFromPath(F('Inter-Medium.otf'), 'InterM');
GlobalFonts.registerFromPath(F('Inter-SemiBold.otf'), 'InterS');
GlobalFonts.registerFromPath(F('Inter-Bold.otf'), 'InterB');
GlobalFonts.registerFromPath(F('Inter-ExtraBold.otf'), 'InterX');
GlobalFonts.registerFromPath(F('ZillaSlab-Bold.ttf'), 'Zilla');
GlobalFonts.registerFromPath(F('ZillaSlab-SemiBold.ttf'), 'ZillaS');
GlobalFonts.registerFromPath(F('DMSerifDisplay-Regular.ttf'), 'DMSerif');
GlobalFonts.registerFromPath(F('SourceSerif4.ttf'), 'SSerif');
GlobalFonts.registerFromPath(F('VT323-Regular.ttf'), 'VT');
GlobalFonts.registerFromPath(F('Caveat.ttf'), 'Caveat');
GlobalFonts.registerFromPath(F('JetBrainsMono-Medium.ttf'), 'Mono');

const W = 1080, H = 1920, FPS = 30, DUR = 90.0, NFR = Math.round(DUR * FPS);

// ---------- Paleta (alternativa de marca: carbón, marfil, ocre) ----------
const C = {
  char: '#1b1a18', char2: '#262421', char3: '#34312c', ink: '#2c2925',
  ivory: '#f2eadb', ivory2: '#e4d8c2', ivory3: '#cbbd a3'.replace(' ', ''),
  ochre: '#c98f26', ochreD: '#9c6c16', mute: '#8d8577', gray: '#6f685e',
  skinK: '#c8906a', skinKd: '#a8714f', skinA: '#b67d5a', skinAd: '#8f5d40',
  nail: '#e2b9a0',
};

// ---------- Tiempos (todo deriva de la locución) ----------
const VT = JSON.parse(fs.readFileSync(path.join(ROOT, 'build', 'vo_timing.json'), 'utf8'));
const LN = Object.fromEntries(VT.lines.map((l) => [l.id, l]));
const flat = (s) => s.replace(/\|\|/g, ' ').replace(/\n/g, ' ');
function wt(id, word) { // instante aproximado en que empieza una palabra
  const l = LN[id]; const s = flat(l.text).toLowerCase(); const i = s.indexOf(word.toLowerCase());
  if (i < 0) throw new Error(`palabra ${word} no está en ${id}`);
  return l.start + (l.end - l.start) * (i / s.length);
}
const T = {};
T.BASIC = wt('s1b', 'BASIC') - 0.08;
T.RET = T.BASIC + 0.45;
T.MATCH = LN.s1d.start - 0.2;
T.RESUELTA = wt('s1e', 'resuelta');
T.DEMO = LN.s1f.start - 0.12;
T.S2 = LN.s2a.start - 0.35;
T.CARD = T.S2 + 0.6;
T.BILLON = wt('s2b', 'un billón') - 0.05;
T.BILLON_OUT = LN.s2c.end + 0.1;
T.BARATO = wt('s2e', 'muy barato') - 0.12;
T.S3 = LN.s3a.start - 0.3;
T.CLOCK = wt('s3a', 'cinco');
T.MORPH = LN.s3b.start - 0.15;
T.POPUP = wt('s3c', 'sugiere');
T.U1 = LN.s3e.start - 0.04;
T.U1_END = LN.s3f.start - 0.12;
T.U2 = wt('s3g', 'usted') - 0.06;
T.S4 = LN.s4a.start - 0.4;
T.SOFT = wt('s4a', 'cada dólar') + 0.1;
T.SIX = wt('s4b', 'seis');
T.S5 = LN.s5a.start - 0.45;
T.UNO = LN.s5b.start; T.DOS = LN.s5c.start; T.QUOTE = LN.s5d.start; T.TRES = LN.s5e.start;
T.CARO = wt('s5f', 'está muy caro');
T.ENTRA = LN.s5g.start - 0.05;
T.S6 = LN.s6a.start - 0.45;
T.BUBBLE = LN.s6c.start - 0.05;
T.DOTS = LN.s6d.start;
T.FINAL = LN.s6e.start + 0.05;
module.exports = { T, LN };

// ---------- utilidades ----------
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, k) => a + (b - a) * k;
const eio = (k) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
const eo = (k) => 1 - Math.pow(1 - k, 3);
const ei = (k) => k * k * k;
const back = (k) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(k - 1, 3) + c1 * Math.pow(k - 1, 2); };
const prog = (t, a, b) => clamp((t - a) / (b - a));
const sm = (t, a, b, f = eio) => f(prog(t, a, b));
function noise1(x, seed = 0) { // ruido suave determinista
  const s = (n) => { const v = Math.sin(n * 127.1 + seed * 311.7) * 43758.5453; return v - Math.floor(v); };
  const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f);
  return lerp(s(i), s(i + 1), u) * 2 - 1;
}
function rr(ctx, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
}
function fillRR(ctx, x, y, w, h, r, fill) { rr(ctx, x, y, w, h, r); ctx.fillStyle = fill; ctx.fill(); }
function txt(ctx, s, x, y, font, fill, align = 'left', base = 'alphabetic') {
  ctx.font = font; ctx.fillStyle = fill; ctx.textAlign = align; ctx.textBaseline = base; ctx.fillText(s, x, y);
}
function shadow(ctx, blur, oy, a = 0.45, ox = 0) { ctx.shadowColor = `rgba(0,0,0,${a})`; ctx.shadowBlur = blur; ctx.shadowOffsetY = oy; ctx.shadowOffsetX = ox; }
function noShadow(ctx) { ctx.shadowColor = 'transparent'; ctx.shadowBlur = 0; ctx.shadowOffsetX = 0; ctx.shadowOffsetY = 0; }
function mk(w, h) { const c = createCanvas(w, h); return [c, c.getContext('2d')]; }
function rnd(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }

// ---------- recursos precomputados ----------
const ASSET = {};
function buildAssets() {
  // grano
  ASSET.grain = [];
  for (let g = 0; g < 4; g++) {
    const [c, x] = mk(540, 960); const id = x.createImageData(540, 960); const r = rnd(99 + g);
    for (let i = 0; i < id.data.length; i += 4) { const v = 128 + (r() - 0.5) * 120; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; }
    x.putImageData(id, 0, 0); ASSET.grain.push(c);
  }
  // viñeta
  { const [c, x] = mk(W, H); const g = x.createRadialGradient(W / 2, H * 0.46, H * 0.25, W / 2, H * 0.5, H * 0.75);
    g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,0.55)'); x.fillStyle = g; x.fillRect(0, 0, W, H); ASSET.vig = c; }
  // patio desenfocado (luz de media mañana sobre baldosa)
  { const [c, x] = mk(W, H); const g = x.createLinearGradient(0, 0, W * 0.3, H);
    g.addColorStop(0, '#a48a68'); g.addColorStop(0.5, '#7d6a52'); g.addColorStop(1, '#4a3f33'); x.fillStyle = g; x.fillRect(0, 0, W, H);
    const r = rnd(7); x.filter = 'blur(38px)';
    for (let i = 0; i < 26; i++) { x.fillStyle = `rgba(${230 + r() * 25},${205 + r() * 30},${150 + r() * 50},${0.12 + r() * 0.25})`; x.beginPath(); x.arc(r() * W, r() * H * 0.7, 40 + r() * 120, 0, 7); x.fill(); }
    for (let i = 0; i < 10; i++) { x.fillStyle = `rgba(40,30,22,${0.2 + r() * 0.25})`; x.beginPath(); x.arc(r() * W, H * 0.5 + r() * H * 0.5, 80 + r() * 160, 0, 7); x.fill(); }
    x.filter = 'none'; ASSET.patio = c; }
  // escritorio (madera oscura, vista cenital)
  { const [c, x] = mk(W, H); x.fillStyle = '#2b2520'; x.fillRect(0, 0, W, H); const r = rnd(3);
    for (let i = 0; i < 160; i++) { const y = r() * H; x.strokeStyle = `rgba(${r() < 0.5 ? '0,0,0' : '255,230,200'},${0.03 + r() * 0.05})`; x.lineWidth = 1 + r() * 4;
      x.beginPath(); x.moveTo(0, y); for (let xx = 0; xx <= W; xx += 60) x.lineTo(xx, y + Math.sin(xx * 0.004 + i) * 10 + r() * 3); x.stroke(); }
    const g = x.createRadialGradient(W * 0.2, H * 0.12, 50, W * 0.4, H * 0.4, H * 0.9); g.addColorStop(0, 'rgba(255,214,150,0.22)'); g.addColorStop(1, 'rgba(0,0,0,0.35)');
    x.fillStyle = g; x.fillRect(0, 0, W, H); ASSET.desk = c; }
  ASSET.sheet = buildSheet(false); ASSET.sheetOld = buildSheet(true);
  ASSET.bill = buildBill();
}

// Hoja de tarea impresa en papel continuo (posición y escala fijas en todo el reel)
const SH = { w: 760, h: 1040, cx: 540, cy: 900 }; // centro en pantalla
const SHEET_LINE1_Y = 330; // y (coordenadas hoja) de la línea que coincide con el monitor
function buildSheet(old) {
  const [c, x] = mk(SH.w, SH.h);
  x.fillStyle = old ? '#e9dcc0' : C.ivory; x.fillRect(0, 0, SH.w, SH.h);
  for (let i = 0; i < 8; i++) { x.fillStyle = old ? 'rgba(150,120,70,0.07)' : 'rgba(120,100,60,0.05)'; x.fillRect(64, 200 + i * 104, SH.w - 128, 52); } // bandas
  for (let y = 26; y < SH.h; y += 52) for (const xx of [28, SH.w - 28]) { x.fillStyle = 'rgba(30,25,20,0.9)'; x.beginPath(); x.arc(xx, y, 9, 0, 7); x.fill(); }
  x.strokeStyle = 'rgba(80,70,60,0.35)'; x.setLineDash([3, 6]); x.lineWidth = 1.5;
  for (const xx of [56, SH.w - 56]) { x.beginPath(); x.moveTo(xx, 0); x.lineTo(xx, SH.h); x.stroke(); }
  x.setLineDash([]);
  const r = rnd(old ? 11 : 5);
  const lines = [['MATEMATICAS  4.B', 250], ['1) 347 + 285 = 632', SHEET_LINE1_Y], ['2) 12 X 8 = 96', 420], ['3) 1000 - 457 = 543', 510],
    ['4) 144 / 12 = 12', 600], ['5) 25 X 25 = 625', 690], ['6) 999 + 1 = 1000', 780], ['READY.', 900]];
  for (const [s, y] of lines) { // impresión de matriz de puntos
    x.font = (s.startsWith('M') ? '26px Mono' : '40px Mono'); x.textBaseline = 'alphabetic';
    for (let p = 0; p < 2; p++) { x.fillStyle = `rgba(40,36,32,${p ? 0.35 : 0.8})`; x.fillText(s, 96 + (p ? 1.5 : 0), y + (p ? 1 : 0)); }
    x.fillStyle = old ? 'rgba(233,220,192,0.35)' : 'rgba(242,234,219,0.35)';
    for (let k = 0; k < 18; k++) x.fillRect(96 + r() * 560, y - 32 + Math.floor(r() * 9) * 4, 560, 1.4);
  }
  if (old) { const g = x.createRadialGradient(SH.w * 0.7, SH.h * 0.8, 50, SH.w / 2, SH.h / 2, SH.h * 0.75); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(110,80,30,0.22)'); x.fillStyle = g; x.fillRect(0, 0, SH.w, SH.h);
    x.strokeStyle = 'rgba(90,70,40,0.25)'; x.lineWidth = 2; x.beginPath(); x.moveTo(0, SH.h * 0.5); x.lineTo(SH.w, SH.h * 0.52); x.stroke(); }
  return c;
}
function buildBill() {
  const w = 300, h = 140; const [c, x] = mk(w, h);
  fillRR(x, 0, 0, w, h, 6, '#a3a58a'); x.strokeStyle = 'rgba(60,66,50,0.55)'; x.lineWidth = 1.2;
  for (let i = 0; i < 26; i++) { x.beginPath(); for (let xx = 0; xx <= w; xx += 6) x.lineTo(xx, 18 + i * 4.3 + Math.sin(xx * 0.05 + i * 0.6) * 6); x.stroke(); }
  x.strokeStyle = 'rgba(50,55,40,0.8)'; x.lineWidth = 3; rr(x, 10, 10, w - 20, h - 20, 4); x.stroke();
  fillRR(x, 22, 30, 80, 80, 40, 'rgba(70,74,58,0.55)');
  txt(x, '100', w - 22, h - 22, '44px Zilla', 'rgba(40,44,32,0.9)', 'right');
  const g = x.createLinearGradient(w / 2 - 20, 0, w / 2 + 20, 0); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(0.5, 'rgba(0,0,0,0.28)'); g.addColorStop(0.52, 'rgba(255,255,255,0.18)'); g.addColorStop(1, 'rgba(0,0,0,0)');
  x.fillStyle = g; x.fillRect(0, 0, w, h); x.fillStyle = 'rgba(0,0,0,0.12)'; x.fillRect(w / 2, 0, w / 2, h);
  return c;
}

// ---------- manos (vista superior, muñeca hacia +y, dedos hacia −y) ----------
function cap(ctx, x, y, w, len, ang) { ctx.save(); ctx.translate(x, y); ctx.rotate(ang); rr(ctx, -w / 2, -len, w, len + w / 2, w / 2); ctx.restore(); }
function hand(ctx, o) {
  const { x, y, rot = 0, s = 1, kid = true, part = 'all', curl = 0, mirror = false, sleeve = '#2f3338', cuff = C.ivory2, pose = null } = o;
  const skin = kid ? C.skinK : C.skinA, dark = kid ? C.skinKd : C.skinAd;
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(mirror ? -s : s, s);
  if (part === 'all' || part === 'back') {
    shadow(ctx, 30, 18, 0.35);
    fillRR(ctx, -64, 40, 128, 900, 34, sleeve); noShadow(ctx);
    fillRR(ctx, -68, 34, 136, 44, 14, cuff);
    ctx.fillStyle = skin; shadow(ctx, 18, 10, 0.25); rr(ctx, -60, -118, 120, 160, 50); ctx.fill(); noShadow(ctx);
    const fx = [-41, -14, 13, 40], fl = [82, 100, 94, 74], fa = [-0.12, -0.04, 0.03, 0.12];
    for (let i = 0; i < 4; i++) {
      const cu = pose === 'point' ? (i === 1 ? 0 : 0.9) : curl; const len = fl[i] * (1 - 0.62 * cu);
      ctx.fillStyle = skin; cap(ctx, fx[i], -100, 27, len, fa[i]); ctx.fill();
      ctx.strokeStyle = dark; ctx.lineWidth = 1.6; cap(ctx, fx[i], -100, 27, len, fa[i]); ctx.stroke();
      ctx.save(); ctx.translate(fx[i], -100); ctx.rotate(fa[i]); fillRR(ctx, -8, -len + 2, 16, 16, 7, cu > 0.5 ? 'rgba(0,0,0,0)' : C.nail); ctx.restore();
    }
    ctx.strokeStyle = dark; ctx.lineWidth = 2; ctx.globalAlpha = 0.5; ctx.beginPath(); ctx.moveTo(-40, -60); ctx.quadraticCurveTo(0, -48, 40, -64); ctx.stroke(); ctx.globalAlpha = 1;
  }
  if ((part === 'all' || part === 'front') && pose !== 'point') {
    ctx.fillStyle = skin; shadow(ctx, 14, 8, 0.3); cap(ctx, -54, -20, 32, 92, -0.95); ctx.fill(); noShadow(ctx);
    ctx.strokeStyle = dark; ctx.lineWidth = 1.6; cap(ctx, -54, -20, 32, 92, -0.95); ctx.stroke();
    ctx.save(); ctx.translate(-54, -20); ctx.rotate(-0.95); fillRR(ctx, -9, -88, 18, 18, 8, C.nail); ctx.restore();
  }
  ctx.restore();
}

function tip(x, y, rot, s, L = 270) { return [x + L * s * Math.sin(rot), y - L * s * Math.cos(rot)]; }
function drawSheet(ctx, cx, cy, rot, s, img, titleK) {
  ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot); ctx.scale(s, s);
  shadow(ctx, 40, 22, 0.45); ctx.drawImage(img, -SH.w / 2, -SH.h / 2); noShadow(ctx);
  if (titleK > 0) { // título compuesto en posproducción, capa editable
    ctx.globalAlpha = clamp(titleK);
    const yy = -SH.h / 2 + 108 + (1 - eo(clamp(titleK))) * 14;
    txt(ctx, 'La tarea del', -SH.w / 2 + 96, yy, '62px Zilla', C.char);
    txt(ctx, 'billón de dólares', -SH.w / 2 + 96, yy + 66, '62px Zilla', C.char);
    ctx.globalAlpha = 1;
  }
  ctx.restore();
}
function drawBill(ctx, x, y, rot, s = 1) { ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); shadow(ctx, 20, 10, 0.35); ctx.drawImage(ASSET.bill, -150, -70); noShadow(ctx); ctx.restore(); }

// ---------- ESCENA 1 ----------
function shake(t, amp = 6, sp = 0.6) { return [noise1(t * sp, 1) * amp, noise1(t * sp, 2) * amp, noise1(t * sp, 3) * 0.004]; }

function shotTrade(ctx, t) { // manos infantiles: hoja + billete (perspectiva del niño)
  ctx.drawImage(ASSET.patio, 0, 0);
  const [dx, dy, dr] = shake(t, 7);
  ctx.save(); ctx.translate(dx, dy);
  const exch = sm(t, T.RESUELTA - 0.05, T.RESUELTA + 0.6);
  const sheetRot = -0.02 + dr; const scx = SH.cx, scy = SH.cy + 40;
  const KS = 1.6, SLV = '#2f3540';
  const LH = { x: 150, y: 1610, rot: 0.42 };
  hand(ctx, { ...LH, s: KS, part: 'back', curl: 0.85, sleeve: SLV });
  const rhx = lerp(950, 900, exch), rhy = lerp(1620, 1450, exch), rhr = lerp(-0.42, -0.62, exch);
  hand(ctx, { x: rhx, y: rhy, rot: rhr, s: KS, part: 'back', curl: lerp(0.85, 0.45, exch), mirror: true, sleeve: SLV });
  drawSheet(ctx, scx, scy, sheetRot, 1, ASSET.sheet, sm(t, 0.25, 1.1));
  hand(ctx, { ...LH, s: KS, part: 'front', sleeve: SLV });
  // mano del compañero (desde arriba) con el billete doblado
  const ch = sm(t, 0, 1.2, eo);
  const cx = lerp(1010, 960, ch) + noise1(t * 0.8, 9) * 6 + exch * 40, cy = lerp(-40, 30, ch) - exch * 80, cr = Math.PI + 0.62;
  hand(ctx, { x: cx, y: cy, rot: cr, s: KS * 0.98, part: 'back', curl: lerp(0.6, 0.85, exch), sleeve: '#57483a', cuff: '#d9ccb4' });
  const [bx0, by0] = tip(cx, cy, cr, KS * 0.98, 205), [bx1, by1] = tip(rhx, rhy, rhr, KS, 215);
  const bk = eio(exch);
  drawBill(ctx, lerp(bx0, bx1, bk), lerp(by0, by1, bk) - Math.sin(bk * Math.PI) * 80, lerp(0.62, -0.6, bk), 1.25);
  hand(ctx, { x: cx, y: cy, rot: cr, s: KS * 0.98, part: 'front', sleeve: '#57483a', cuff: '#d9ccb4' });
  hand(ctx, { x: rhx, y: rhy, rot: rhr, s: KS, part: 'front', mirror: true, sleeve: SLV });
  ctx.restore();
}

// Commodore: monitor + teclado con luz de ventana
const MON = { x: 110, y: 250, w: 860, h: 720 }; // bisel
const SCR = { x: 168, y: 300, w: 744, h: 600 }; // pantalla
const C64 = { bg: '#3e32a2', border: '#7c70da', fg: '#a8a0f0' };
function drawC64(ctx, t, lines, cursorOn, pressK, keyboard = true) {
  ctx.fillStyle = '#231c17'; ctx.fillRect(0, 0, W, H);
  const lg = ctx.createLinearGradient(0, 0, W, H * 0.7); lg.addColorStop(0, 'rgba(255,200,130,0.35)'); lg.addColorStop(0.6, 'rgba(255,190,120,0.04)'); lg.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = lg; ctx.fillRect(0, 0, W, H);
  // ventana (sombra de persiana)
  ctx.save(); ctx.globalAlpha = 0.07; ctx.fillStyle = '#fff2d8'; for (let i = 0; i < 6; i++) { ctx.beginPath(); ctx.moveTo(-100, 120 + i * 120); ctx.lineTo(500, -100 + i * 120); ctx.lineTo(500, -60 + i * 120); ctx.lineTo(-100, 160 + i * 120); ctx.fill(); } ctx.restore();
  // monitor
  shadow(ctx, 60, 30, 0.6); fillRR(ctx, MON.x, MON.y, MON.w, MON.h + 70, 40, '#b9ad94'); noShadow(ctx);
  const bg = ctx.createLinearGradient(0, MON.y, 0, MON.y + MON.h); bg.addColorStop(0, 'rgba(255,240,210,0.35)'); bg.addColorStop(1, 'rgba(0,0,0,0.25)');
  fillRR(ctx, MON.x, MON.y, MON.w, MON.h + 70, 40, bg);
  fillRR(ctx, SCR.x - 22, SCR.y - 22, SCR.w + 44, SCR.h + 44, 36, '#1d1a17');
  ctx.save(); rr(ctx, SCR.x, SCR.y, SCR.w, SCR.h, 30); ctx.clip();
  ctx.fillStyle = C64.border; ctx.fillRect(SCR.x, SCR.y, SCR.w, SCR.h);
  ctx.fillStyle = C64.bg; ctx.fillRect(SCR.x + 44, SCR.y + 44, SCR.w - 88, SCR.h - 88);
  ctx.shadowColor = 'rgba(170,160,255,0.8)'; ctx.shadowBlur = 10;
  ctx.font = '44px VT'; ctx.textBaseline = 'alphabetic'; ctx.fillStyle = C64.fg; ctx.textAlign = 'left';
  for (const l of lines) ctx.fillText(l.s, l.x ?? SCR.x + 64, l.y);
  if (cursorOn) { const last = lines[lines.length - 1]; ctx.fillRect(last.cx ?? SCR.x + 64, last.cy ?? last.y + 12, 22, 34); }
  noShadow(ctx);
  ctx.fillStyle = 'rgba(0,0,0,0.18)'; for (let y = SCR.y; y < SCR.y + SCR.h; y += 4) ctx.fillRect(SCR.x, y, SCR.w, 1.6);
  const vg = ctx.createRadialGradient(W / 2, SCR.y + SCR.h / 2, 150, W / 2, SCR.y + SCR.h / 2, 520); vg.addColorStop(0, 'rgba(255,255,255,0.06)'); vg.addColorStop(1, 'rgba(0,0,0,0.45)');
  ctx.fillStyle = vg; ctx.fillRect(SCR.x, SCR.y, SCR.w, SCR.h);
  ctx.fillStyle = 'rgba(255,240,220,0.08)'; ctx.beginPath(); ctx.ellipse(SCR.x + 200, SCR.y + 120, 260, 90, -0.4, 0, 7); ctx.fill();
  ctx.restore();
  if (!keyboard) return;
  // teclado (perspectiva frontal ligera)
  const ky = 1180; shadow(ctx, 50, 20, 0.6); fillRR(ctx, 30, ky, W - 60, 900, 30, '#9d8f76'); noShadow(ctx);
  const kg = ctx.createLinearGradient(0, ky, 0, ky + 600); kg.addColorStop(0, 'rgba(255,230,190,0.3)'); kg.addColorStop(1, 'rgba(0,0,0,0.3)'); fillRR(ctx, 30, ky, W - 60, 900, 30, kg);
  const kw = 84, kh = 92, gap = 10;
  for (let r = 0; r < 5; r++) for (let k = 0; k < 10; k++) {
    let x = 56 + k * (kw + gap) + (r % 2) * 22, y = ky + 50 + r * (kh + gap);
    const isRet = r === 2 && k >= 8; if (r === 2 && k === 9) continue;
    let w = isRet ? kw * 2 + gap : kw, press = isRet ? pressK : 0;
    if (x + w > W - 40) continue;
    fillRR(ctx, x, y + 10, w, kh, 12, '#2a221d');
    fillRR(ctx, x, y + press * 8, w, kh - 4, 12, isRet ? '#4e4037' : '#463930');
    fillRR(ctx, x + 6, y + 4 + press * 8, w - 12, kh - 22, 10, isRet ? '#5e4f44' : '#55463b');
    if (isRet) txt(ctx, 'RETURN', x + w / 2, y + 56 + press * 8, '26px InterB', '#e8dcc5', 'center');
  }
}
function c64RunLines(t) {
  const L1y = SH.cy + 40 - SH.h / 2 + SHEET_LINE1_Y; // coincide con la línea 1 de la hoja
  const ls = [{ s: 'READY.', y: L1y - 3 * 58 }, { s: '10 PRINT "1) 347 + 285 =";347+285', y: L1y - 2 * 58, x: SCR.x + 64 }, { s: 'RUN', y: L1y - 58 }];
  if (t >= T.RET + 0.05) { ls.push({ s: '1) 347 + 285 = 632', y: L1y, x: SH.cx - SH.w / 2 + 96 }); ls.push({ s: 'READY.', y: L1y + 58 }); }
  return ls;
}
function shotC64(ctx, t) {
  const lt = t - T.BASIC;
  const z = lerp(1.0, 1.06, sm(t, T.BASIC, T.MATCH)); // empuje suave, pivote en la línea
  const piv = [SH.cx - 100, SH.cy + 40 - SH.h / 2 + SHEET_LINE1_Y];
  ctx.save(); ctx.translate(piv[0], piv[1]); ctx.scale(z, z); ctx.translate(-piv[0], -piv[1]);
  const press = t < T.RET ? sm(t, T.RET - 0.18, T.RET) : 1 - sm(t, T.RET + 0.08, T.RET + 0.3);
  const lines = c64RunLines(t); const blink = Math.floor(t * 2.5) % 2 === 0;
  drawC64(ctx, t, lines, blink && t >= T.RET, press);
  // dedo infantil pulsando RETURN
  const ret = { x: 56 + 8 * 94 + 94, y: 1180 + 50 + 2 * 102 + 40 };
  const fin = sm(t, T.BASIC - 0.1, T.RET - 0.12, eo) - sm(t, T.RET + 0.35, T.RET + 0.9) * 0.6;
  ctx.save(); ctx.translate(ret.x + 40, lerp(2300, ret.y + 300 + press * 10, fin)); ctx.rotate(-0.18);
  hand(ctx, { x: 0, y: 0, s: 1.55, part: 'all', pose: 'point', sleeve: '#2f3540', rot: 0 });
  ctx.restore();
  ctx.restore();
  return lt;
}
function shotDemo(ctx, t) { // «Ninguno me pidió una demo»: el chiste está en el silencio
  const z = lerp(1.32, 1.4, prog(t, T.DEMO, T.S2));
  ctx.save(); ctx.translate(W / 2, SCR.y + SCR.h / 2); ctx.scale(z, z); ctx.translate(-W / 2, -(SCR.y + SCR.h / 2) - 40);
  const cmd = 'LOAD "DEMO",8'; const n = Math.floor(clamp((t - T.DEMO - 0.1) / 0.9) * cmd.length);
  const y0 = SCR.y + 150; const ls = [{ s: 'READY.', y: y0 }, { s: cmd.slice(0, n), y: y0 + 56 }];
  const after = t - (T.DEMO + 1.15);
  if (after > 0) ls.push({ s: 'SEARCHING FOR DEMO', y: y0 + 112 });
  if (after > 0.55) ls.push({ s: '?FILE NOT FOUND  ERROR', y: y0 + 168 });
  if (after > 0.75) ls.push({ s: 'READY.', y: y0 + 224 });
  const last = ls[ls.length - 1];
  if (after <= 0) { last.cx = SCR.x + 64 + n * 22.5; last.cy = last.y - 32; } else { ls.push({ s: '', y: last.y + 56 }); }
  drawC64(ctx, t, ls, Math.floor(t * 2.5) % 2 === 0, 0, false);
  ctx.restore();
}

// ---------- ESCENA 2-3: escritorio ----------
function deskObjects(ctx, t, o = {}) {
  ctx.drawImage(ASSET.desk, 0, 0);
  // taza
  shadow(ctx, 30, 16, 0.5); ctx.fillStyle = '#e9e0cf'; ctx.beginPath(); ctx.arc(160, 300, 105, 0, 7); ctx.fill(); noShadow(ctx);
  ctx.fillStyle = '#e9e0cf'; rr(ctx, 250, 270, 70, 60, 26); ctx.fill(); ctx.fillStyle = '#2b2520'; rr(ctx, 266, 284, 40, 32, 14); ctx.fill();
  ctx.fillStyle = '#3a2416'; ctx.beginPath(); ctx.arc(160, 300, 84, 0, 7); ctx.fill(); ctx.fillStyle = 'rgba(255,230,190,0.12)'; ctx.beginPath(); ctx.ellipse(135, 275, 40, 18, -0.5, 0, 7); ctx.fill();
  // lápiz
  ctx.save(); ctx.translate(950, 520); ctx.rotate(1.2); shadow(ctx, 10, 6, 0.4); fillRR(ctx, -8, -160, 16, 300, 4, C.ochreD); noShadow(ctx); fillRR(ctx, -8, 120, 16, 24, 3, '#d8c9a8'); ctx.restore();
  // portátil (teclado) abajo
  if (o.laptop !== false) { const ly = o.laptopY ?? 1580; shadow(ctx, 40, 18, 0.55); fillRR(ctx, 60, ly, 960, 520, 30, '#3b3935'); noShadow(ctx);
    for (let r = 0; r < 4; r++) for (let k = 0; k < 12; k++) fillRR(ctx, 100 + k * 74, ly + 40 + r * 74, 62, 62, 8, '#26241f'); }
  // reloj de escritorio (arriba derecha)
  if (o.clock) drawClock(ctx, t, o.clockScale ?? 1);
  // teléfono
  if (o.phone !== false) drawPhoneFlat(ctx, o.phoneX ?? 975, o.phoneY ?? 1300, o.phoneRot ?? 0.12, 1);
}
function drawClock(ctx, t, s = 1) {
  const x = 860, y = 250; ctx.save(); ctx.translate(x, y); ctx.scale(s * 0.82, s * 0.82);
  shadow(ctx, 30, 14, 0.5); fillRR(ctx, -150, -70, 300, 140, 26, '#151412'); noShadow(ctx);
  fillRR(ctx, -134, -54, 268, 108, 18, '#0d0c0b');
  const five = t >= T.CLOCK; const flash = five ? 1 - prog(t, T.CLOCK, T.CLOCK + 0.6) : 0;
  ctx.shadowColor = five ? 'rgba(201,143,38,0.9)' : 'rgba(242,234,219,0.5)'; ctx.shadowBlur = 14 + flash * 30;
  txt(ctx, five ? '5:00' : '4:59', -22, 26, '72px InterB', five ? C.ochre : C.ivory, 'center');
  txt(ctx, 'p. m.', 104, 24, '28px InterS', five ? C.ochre : C.ivory2, 'center'); noShadow(ctx);
  ctx.restore();
}
function drawPhoneFlat(ctx, x, y, rot, s, screen) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s);
  shadow(ctx, 40, 20 * s, 0.6); fillRR(ctx, -95, -190, 190, 380, 30, '#111110'); noShadow(ctx);
  fillRR(ctx, -86, -181, 172, 362, 24, screen || '#1d1c1a');
  ctx.fillStyle = 'rgba(255,255,255,0.05)'; ctx.beginPath(); ctx.moveTo(-86, -181); ctx.lineTo(60, -181); ctx.lineTo(-86, 60); ctx.fill();
  ctx.restore();
}
function editorialCard(ctx, t) {
  const k = sm(t, T.CARD, T.CARD + 0.7, eo);
  if (k <= 0) return;
  const s = lerp(1.12, 1, k), rot = lerp(-0.08, -0.025, k);
  ctx.save(); ctx.translate(500, 760); ctx.rotate(rot); ctx.scale(s, s); ctx.globalAlpha = clamp(k * 1.5);
  shadow(ctx, lerp(80, 40, k), lerp(50, 24, k), 0.55); fillRR(ctx, -380, -270, 760, 540, 6, '#f5efe3'); noShadow(ctx);
  ctx.fillStyle = C.char; ctx.fillRect(-320, -210, 90, 6);
  txt(ctx, 'Services:', -320, -110, '80px DMSerif', C.char);
  txt(ctx, 'The New Software', -320, -22, '80px DMSerif', C.char);
  ctx.fillStyle = 'rgba(28,26,24,0.25)'; ctx.fillRect(-320, 40, 640, 2);
  txt(ctx, 'Julien Bek · Sequoia Capital', -320, 112, '38px InterM', C.ink);
  txt(ctx, '5 de marzo de 2026', -320, 172, '28px InterR', C.gray);
  ctx.restore();
}
function kinetic(ctx, t) { // «UN BILLÓN DE DÓLARES»
  const a = T.BILLON, out = sm(t, T.BILLON_OUT - 0.35, T.BILLON_OUT);
  if (t < a - 0.1 || out >= 1) return;
  ctx.save(); ctx.globalAlpha = 0.9 * sm(t, a - 0.1, a + 0.2) * (1 - out); ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H); ctx.restore();
  const words = [['UN', 0, 470], ['BILLÓN', 0.18, 650], ['DE', 0.42, 790], ['DÓLARES', 0.56, 970]];
  for (const [w, d, y] of words) {
    const k = sm(t, a + d, a + d + 0.35, back); if (k <= 0) continue;
    ctx.save(); ctx.globalAlpha = clamp(k) * (1 - out); ctx.translate(486, y); ctx.scale(lerp(0.6, 1, k), lerp(0.6, 1, k));
    const big = w.length > 2; txt(ctx, w, 0, 0, big ? '168px Zilla' : '110px Zilla', big ? C.ochre : C.ivory, 'center');
    ctx.restore();
  }
}
function shotDesk2(ctx, t) {
  const z = lerp(1.0, 1.05, prog(t, T.S2, T.S3));
  ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2);
  deskObjects(ctx, t, { clock: false });
  drawSheet(ctx, SH.cx, SH.cy + 40, -0.02, 1, ASSET.sheetOld, 1);
  editorialCard(ctx, t);
  ctx.restore();
  kinetic(ctx, t);
}
function shotBillFlash(ctx, t) { // vuelve un instante al billete doblado
  ctx.drawImage(ASSET.patio, 0, 0);
  const k = prog(t, T.BARATO, T.BARATO + 0.8);
  drawBill(ctx, 540, 900, -0.25 + k * 0.03, lerp(2.6, 2.75, k));
}

// ---------- Interfaz comercial ----------
const CLIENTS = ['Ferretería Andina', 'Clínica del Sol', 'Café Girón', 'Textiles Lebrija', 'Mueblería Real', 'Agro Santander', 'Óptica Cabecera', 'Lácteos Piedecuesta',
  'Hotel Chicamocha', 'Taller Sotomayor', 'Panadería La Ceiba', 'Dental Floridablanca', 'Grupo Ruitoque', 'Viveros Málaga', 'Calzado San Gil', 'Imprenta Prado'];
function quoteRow(i) { const n = 417 + i; const v = (2 + ((i * 37) % 9)) * 1000 + ((i * 113) % 10) * 100; return { id: `COT-0${n}`, c: CLIENTS[i % CLIENTS.length], v: `$${(v * 1000).toLocaleString('es-CO').replace(/,/g, '.')}` }; }
const PANEL = { x: SH.cx - SH.w / 2, y: SH.cy + 40 - SH.h / 2, w: SH.w, h: SH.h };
function drawQuotePanel(ctx, t, o = {}) { // panel en coordenadas de la hoja (mismo rectángulo)
  const { x, y, w, h } = PANEL; const rowA = o.rowA || (() => 1);
  shadow(ctx, 40, 22, 0.45); fillRR(ctx, x, y, w, h, 14, C.ivory); noShadow(ctx);
  fillRR(ctx, x, y, w, 56, 14, C.char3); ctx.fillStyle = C.char3; ctx.fillRect(x, y + 30, w, 26);
  for (let i = 0; i < 3; i++) { ctx.fillStyle = ['#8a8175', '#6f685e', '#5a554d'][i]; ctx.beginPath(); ctx.arc(x + 30 + i * 24, y + 28, 7, 0, 7); ctx.fill(); }
  txt(ctx, 'Cotizaciones · Semana 45', x + 110, y + 37, '22px InterS', C.ivory);
  txt(ctx, 'N.º', x + 28, y + 92, '15px InterB', C.gray); txt(ctx, 'Cliente', x + 150, y + 92, '15px InterB', C.gray);
  txt(ctx, 'Valor', x + 420, y + 92, '15px InterB', C.gray); txt(ctx, 'Estado', x + 560, y + 92, '15px InterB', C.gray);
  ctx.fillStyle = 'rgba(28,26,24,0.2)'; ctx.fillRect(x + 20, y + 104, w - 40, 1.5);
  const rh = 23.4;
  for (let i = 0; i < 40; i++) {
    const r = quoteRow(i), yy = y + 128 + i * rh; const ra = rowA(i); if (ra <= 0) continue; ctx.save(); ctx.globalAlpha *= ra;
    if (i % 2 === 0) { ctx.fillStyle = 'rgba(28,26,24,0.035)'; ctx.fillRect(x + 20, yy - 16, w - 40, rh); }
    txt(ctx, r.id, x + 28, yy, '14px Mono', C.ink); txt(ctx, r.c, x + 150, yy, '15px InterM', C.ink); txt(ctx, r.v, x + 420, yy, '14px Mono', C.ink);
    fillRR(ctx, x + 556, yy - 14, 176, 19, 9.5, 'rgba(201,143,38,0.16)'); txt(ctx, 'Seguimiento pendiente', x + 566, yy, '12.5px InterB', C.ochreD); ctx.restore();
  }
}
const ROW1 = { x: PANEL.x + 380, y: PANEL.y + 122 }; // centro aprox. de la fila 1
function counterChip(ctx, a, label = '40 pendientes', pulse = 0) {
  if (a <= 0) return;
  ctx.save(); ctx.globalAlpha = a; ctx.translate(480, 368); ctx.scale(0.85 + pulse * 0.06, 0.85 + pulse * 0.06);
  shadow(ctx, 24, 10, 0.5); fillRR(ctx, -230, -48, 460, 96, 48, C.char); noShadow(ctx);
  ctx.strokeStyle = C.ochre; ctx.lineWidth = 3; rr(ctx, -230, -48, 460, 96, 48); ctx.stroke();
  ctx.fillStyle = C.ochre; ctx.beginPath(); ctx.arc(-178, 0, 12, 0, 7); ctx.fill();
  txt(ctx, label, 20, 2, '52px InterB', C.ochre, 'center', 'middle');
  ctx.restore();
}
function aiPopup(ctx, t) {
  const k = sm(t, T.POPUP - 0.1, T.POPUP + 0.35, back); if (k <= 0) return;
  const msg = 'Espero que se encuentre muy bien…'; const n = Math.floor(clamp((t - T.POPUP - 0.25) / 1.3) * msg.length);
  ctx.save(); ctx.translate(486, 1140); ctx.scale(lerp(0.85, 1, k), lerp(0.85, 1, k)); ctx.globalAlpha = clamp(k);
  shadow(ctx, 50, 24, 0.55); fillRR(ctx, -360, -150, 720, 300, 22, '#fbf7ef'); noShadow(ctx);
  fillRR(ctx, -330, -120, 190, 40, 20, C.char3); txt(ctx, '✦ Sugerencia IA', -235, -92, '20px InterS', C.ivory, 'center');
  txt(ctx, msg.slice(0, n), -330, 4, 'italic 40px SSerif', C.char);
  if (n < msg.length && Math.floor(t * 4) % 2) { ctx.fillStyle = C.char; ctx.fillRect(-330 + ctx.measureText(msg.slice(0, n)).width + 4, -30, 3, 44); }
  fillRR(ctx, 70, 60, 260, 56, 28, C.char); txt(ctx, 'Insertar', 200, 96, '24px InterS', C.ivory, 'center');
  ctx.restore();
}
function rowCard(ctx, t) { // al principio solo vemos una fila
  const inK = sm(t, T.MORPH + 0.15, T.MORPH + 0.5, eo), outK = sm(t, T.MORPH + 1.35, T.MORPH + 1.85);
  if (inK <= 0 || outK >= 1) return;
  const ty = lerp(870, ROW1.y, eio(outK)), sc = lerp(1, 0.35, eio(outK));
  ctx.save(); ctx.globalAlpha = inK * (1 - outK); ctx.translate(486, ty); ctx.scale(sc * lerp(0.92, 1, inK), sc * lerp(0.92, 1, inK));
  shadow(ctx, 40, 18, 0.5); fillRR(ctx, -378, -120, 756, 240, 22, '#fbf7ef'); noShadow(ctx);
  txt(ctx, 'COT-0417 · Ferretería Andina', -340, -46, '42px InterB', C.char);
  txt(ctx, '$2.000.000', -340, 18, '36px Mono', C.ink);
  fillRR(ctx, -344, 44, 470, 58, 29, 'rgba(201,143,38,0.2)'); ctx.fillStyle = C.ochre; ctx.beginPath(); ctx.arc(-314, 73, 9, 0, 7); ctx.fill();
  txt(ctx, 'Seguimiento pendiente', -292, 86, '34px InterB', C.ochreD);
  ctx.restore();
}
function shotDesk3(ctx, t) {
  // vista cenital; reloj; hoja → cotización (corte por coincidencia de forma)
  const morph = sm(t, T.MORPH, T.MORPH + 0.4);
  const cascade = (i) => i === 0 ? 1 : sm(t, T.MORPH + 1.6 + i * 0.022, T.MORPH + 1.9 + i * 0.022);
  const z = lerp(1.22, 1.0, sm(t, T.MORPH + 1.4, LN.s3b.end + 0.4)); // la cámara retrocede
  ctx.save(); ctx.translate(486, 900); ctx.scale(z, z); ctx.translate(-486, -900);
  deskObjects(ctx, t, { clock: true, clockScale: lerp(1.15, 1, sm(t, T.CLOCK, T.CLOCK + 0.5)) });
  if (morph < 1) drawSheet(ctx, SH.cx, SH.cy + 40, -0.02 * (1 - morph), 1, ASSET.sheetOld, 1);
  if (morph > 0) { ctx.save(); ctx.globalAlpha = morph; drawQuotePanel(ctx, t, { rowA: cascade }); ctx.restore(); }
  ctx.restore();
  rowCard(ctx, t);
  counterChip(ctx, sm(t, T.MORPH + 1.7, T.MORPH + 2.1), '40 pendientes', Math.max(0, Math.sin(clamp(prog(t, LN.s3c.end, LN.s3c.end + 0.6)) * Math.PI)));
  aiPopup(ctx, t);
}

// manos adultas: apartar teclado / tomar teléfono
function shotPushKeyboard(ctx, t) {
  const k = sm(t, T.U1 + 0.05, T.U1 + 0.5, eo);
  ctx.drawImage(ASSET.desk, 0, 0);
  const ky = lerp(820, 560, k);
  ctx.save(); ctx.translate(540, ky); ctx.rotate(lerp(0, -0.06, k));
  shadow(ctx, 50, 24, 0.6); fillRR(ctx, -500, -300, 1000, 600, 34, '#3b3935'); noShadow(ctx);
  for (let r = 0; r < 6; r++) for (let c = 0; c < 12; c++) { fillRR(ctx, -460 + c * 77, -260 + r * 80, 66, 66, 9, '#26241f'); fillRR(ctx, -456 + c * 77, -258 + r * 80, 58, 54, 8, '#2f2d29'); }
  ctx.restore();
  hand(ctx, { x: 470 + k * 10, y: ky + 640, rot: -0.1, s: 2.3, kid: false, part: 'all', curl: 0, sleeve: '#2a2d33', cuff: '#d6cdbd' });
}
function shotGrabPhone(ctx, t, t0, caller) {
  const lift = sm(t, t0 + 0.25, t0 + 0.75, eo);
  ctx.drawImage(ASSET.desk, 0, 0);
  if (caller) { ctx.save(); ctx.globalAlpha = 1 - lift * 0.4; drawSheet(ctx, 330, 760, -0.12, 0.9, ASSET.sheetOld, 1); ctx.restore(); }
  const s = lerp(2.2, 2.6, lift), px = 560, py = lerp(900, 880, lift);
  const scr = caller ? '#24221f' : '#1d1c1a';
  ctx.save(); ctx.translate(px, py); ctx.rotate(lerp(0.1, 0.02, lift)); ctx.scale(s, s);
  shadow(ctx, 40 + lift * 50, 14 + lift * 30, 0.6); fillRR(ctx, -95, -190, 190, 380, 30, '#111110'); noShadow(ctx);
  fillRR(ctx, -86, -181, 172, 362, 24, scr);
  if (caller) { txt(ctx, 'Llamando…', 0, -100, '13px InterM', C.ivory2, 'center'); txt(ctx, caller, 0, -74, '17px InterB', C.ivory, 'center');
    ctx.fillStyle = C.ochre; ctx.beginPath(); ctx.arc(0, 110, 22, 0, 7); ctx.fill(); }
  ctx.restore();
  const hx = lerp(1350, 1120, sm(t, t0, t0 + 0.3, eo)), hy = lerp(1500, 1260, sm(t, t0, t0 + 0.3, eo)) - lift * 60;
  hand(ctx, { x: hx, y: hy, rot: -1.2, s: 2.6, kid: false, part: 'all', curl: lerp(0.2, 0.75, sm(t, t0 + 0.15, t0 + 0.35)), mirror: true, sleeve: '#2a2d33', cuff: '#d6cdbd' });
}
function shotWhoCalls(ctx, t) { // ¿Quién llama al cliente? — fila con teléfono
  ctx.save(); deskObjects(ctx, t, { clock: true });
  const px = ROW1.x, py = ROW1.y; ctx.translate(500, 860); ctx.scale(1.9, 1.9); ctx.translate(-(PANEL.x + 440), -py - 60); drawQuotePanel(ctx, t); ctx.restore();
  ctx.save(); ctx.translate(486, 1080); const k = sm(t, T.U1_END, T.U1_END + 0.3, back); ctx.scale(k, k);
  shadow(ctx, 30, 12, 0.5); fillRR(ctx, -330, -60, 660, 120, 60, C.char); noShadow(ctx);
  txt(ctx, 'Tel. (607) 634 2187', 30, 14, '44px InterB', C.ivory, 'center'); ctx.restore();
  counterChip(ctx, 1);
}

// ---------- ESCENA 4: gráfico ----------
function shotChart(ctx, t) {
  ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H);
  const into = sm(t, T.S4, T.S4 + 0.7);
  // la línea de la cotización se convierte en la base del gráfico
  const base = 1080; const lx0 = lerp(PANEL.x + 20, 150, into), lx1 = lerp(PANEL.x + PANEL.w - 20, 860, into), ly = lerp(PANEL.y + 104 + 23.4, base, into);
  if (into < 1) { ctx.save(); ctx.globalAlpha = 1 - into; ctx.translate(0, (base - ly) * 0); drawQuotePanel(ctx, t); ctx.restore(); }
  ctx.fillStyle = into < 1 ? C.ochre : C.ivory; ctx.fillRect(lx0, ly - 2, lx1 - lx0, 5);
  const u = 118, bw = 190, gap = 6;
  const sk = sm(t, T.SOFT - 0.05, T.SOFT + 0.3, back);
  if (sk > 0) { const hgt = u * sk; fillRR(ctx, 200, base - 3 - hgt, bw, hgt, 6, C.ivory); if (sk > 0.6) txt(ctx, 'US$1', 200 + bw / 2, base - 40, '40px InterX', C.char, 'center'); }
  if (t > T.SOFT) { ctx.globalAlpha = sm(t, T.SOFT, T.SOFT + 0.3); txt(ctx, 'US$1 · Software', 200 + bw / 2, base + 52, '32px InterB', C.ivory, 'center'); ctx.globalAlpha = 1; }
  for (let i = 0; i < 6; i++) {
    const ta = T.SIX + i * 0.27; const k = sm(t, ta, ta + 0.24, eo); if (k <= 0) continue;
    const yTop = base - 3 - (i + 1) * u - i * gap; const yy = lerp(yTop - 260, yTop, k);
    ctx.globalAlpha = clamp(k * 2); fillRR(ctx, 600, yy, bw, u, 6, C.ochre); txt(ctx, 'US$1', 600 + bw / 2, yy + u / 2 + 14, '36px InterX', C.char, 'center'); ctx.globalAlpha = 1;
  }
  const done = T.SIX + 5 * 0.27 + 0.24;
  if (t > done) { ctx.globalAlpha = sm(t, done, done + 0.3); txt(ctx, 'US$6 · Servicios', 600 + bw / 2, base + 52, '32px InterB', C.ochre, 'center'); ctx.globalAlpha = 1; }
  if (t > T.SOFT) { ctx.globalAlpha = sm(t, T.SOFT, T.SOFT + 0.4) * 0.85; txt(ctx, 'Fuente: Sequoia Capital', 150, base + 125, '30px InterM', C.ivory2); ctx.globalAlpha = 1; }
}

// ---------- ESCENA 5: el caso avanza ----------
const P5 = { x: 108, y: 420, w: 828, h: 840 };
function stepLabel(ctx, t, t0, n, label) {
  const k = sm(t, t0 + 0.1, t0 + 0.45, back); if (k <= 0) return;
  ctx.save(); ctx.globalAlpha = clamp(k); ctx.translate(108, 330); ctx.scale(lerp(0.9, 1, k), lerp(0.9, 1, k));
  shadow(ctx, 20, 8, 0.5); fillRR(ctx, 0, -46, 740, 92, 46, C.ivory); noShadow(ctx);
  ctx.fillStyle = C.ochre; ctx.beginPath(); ctx.arc(46, 0, 34, 0, 7); ctx.fill(); txt(ctx, String(n), 46, 2, '44px InterX', C.char, 'center', 'middle');
  txt(ctx, label, 100, 2, '46px InterB', C.char, 'left', 'middle'); ctx.restore();
}
function cursorArrow(ctx, x, y, s = 1, click = 0) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  if (click > 0) { ctx.strokeStyle = `rgba(201,143,38,${1 - click})`; ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(0, 0, 20 + click * 40, 0, 7); ctx.stroke(); }
  shadow(ctx, 8, 4, 0.5); ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, 44); ctx.lineTo(11, 33); ctx.lineTo(20, 52); ctx.lineTo(28, 48); ctx.lineTo(19, 30); ctx.lineTo(34, 30); ctx.closePath(); ctx.fill(); noShadow(ctx);
  ctx.strokeStyle = C.char; ctx.lineWidth = 2.5; ctx.stroke(); ctx.restore();
}
const REPORT = [
  ['Ferretería Andina', 'Pidió llamada', 'Viernes, 10 a. m.'],
  ['Clínica del Sol', 'Sin respuesta', 'Reenviar lunes'],
  ['Café Girón', 'Aprobó', 'Enviar contrato'],
  ['Textiles Lebrija', 'Pidió descuento', 'Revisar margen'],
  ['Mueblería Real', 'Sin respuesta', 'Reenviar lunes'],
];
function shotSell(ctx, t, freeze) {
  const tt = freeze ? Math.min(t, T.CARO + 0.25) : t; // el movimiento se detiene en «está muy caro»
  ctx.drawImage(ASSET.desk, 0, 0); ctx.fillStyle = 'rgba(20,18,16,0.55)'; ctx.fillRect(0, 0, W, H);
  const { x, y, w, h } = P5;
  const enter = sm(tt, T.S5, T.S5 + 0.5, eo);
  ctx.save(); ctx.translate(0, (1 - enter) * 120); ctx.globalAlpha = enter;
  shadow(ctx, 50, 24, 0.5); fillRR(ctx, x, y, w, h, 18, C.ivory); noShadow(ctx);
  fillRR(ctx, x, y, w, 62, 18, C.char3); ctx.fillStyle = C.char3; ctx.fillRect(x, y + 34, w, 28);
  txt(ctx, 'Cotizaciones · Semana 45', x + 30, y + 41, '24px InterS', C.ivory);
  // pestañas
  const tabs = [['Todas', x + 28], ['Seguimiento de cotizaciones', x + 148], ['Facturas', x + 610]];
  const sel = sm(tt, T.UNO + 0.75, T.UNO + 0.95);
  for (const [s, tx] of tabs) {
    const isSel = s.startsWith('Seg'); const tw = (ctx.font = '27px InterS', ctx.measureText(s).width);
    if (isSel && sel > 0) { fillRR(ctx, tx - 14, y + 86, tw + 28, 50, 25, `rgba(201,143,38,${0.25 * sel})`); }
    txt(ctx, s, tx, y + 121, '27px InterS', isSel && sel > 0.5 ? C.ochreD : C.gray);
  }
  ctx.fillStyle = 'rgba(28,26,24,0.15)'; ctx.fillRect(x + 20, y + 150, w - 40, 2);
  const isReport = tt >= T.DOS + 0.15;
  if (!isReport) {
    for (let i = 0; i < 10; i++) { const r = quoteRow(i), yy = y + 214 + i * 64;
      txt(ctx, r.c, x + 28, yy, '30px InterM', C.ink); txt(ctx, r.v, x + 370, yy, '27px Mono', C.ink);
      fillRR(ctx, x + 590, yy - 28, 200, 40, 20, 'rgba(201,143,38,0.16)'); txt(ctx, 'Pendiente', x + 690, yy, '25px InterB', C.ochreD, 'center'); }
  } else {
    // entrega verificable: fecha del viernes subrayada
    txt(ctx, 'Entrega: viernes 6 de nov., 5:00 p. m.', x + 28, y + 214, '34px InterB', C.char);
    const ul = sm(tt, T.DOS + 0.4, T.DOS + 1.0); ctx.font = '34px InterB'; const fw = ctx.measureText('viernes 6 de nov.').width, fx = x + 28 + ctx.measureText('Entrega: ').width;
    ctx.fillStyle = C.ochre; ctx.fillRect(fx, y + 226, fw * ul, 7);
    const cols = [x + 24, x + 292, x + 548];
    ['Cliente', 'Respuesta', 'Próxima acción'].forEach((s, i) => txt(ctx, s, cols[i], y + 290, '26px InterB', C.gray));
    ctx.fillStyle = 'rgba(28,26,24,0.15)'; ctx.fillRect(x + 16, y + 308, w - 32, 2);
    // «Tres»: la IA agrupa por fecha
    const grp = sm(tt, T.TRES + 0.5, T.TRES + 1.3);
    const order = [2, 3, 0, 1, 4]; // hoy, hoy, viernes, lunes, lunes
    const gy = (gi) => y + 362 + gi * 64 + (gi >= 2 ? 34 : 0) + (gi >= 3 ? 34 : 0);
    const rowsY = (i) => { const plain = y + 362 + i * 64; return lerp(plain, gy(order.indexOf(i)), grp); };
    if (grp > 0.3) { ctx.globalAlpha = enter * sm(grp, 0.3, 1);
      [['HOY', 0], ['VIERNES', 2], ['LUNES', 3]].forEach(([s, gi]) => txt(ctx, s, x + 24, gy(gi) - 42, '19px InterX', C.ochreD));
      ctx.globalAlpha = enter; }
    REPORT.forEach((r, i) => {
      const yy = rowsY(i); const hi = i === 0;
      if (hi) { const hk = sm(tt, T.DOS + 0.6, T.DOS + 1.0); fillRR(ctx, x + 12, yy - 42, w - 24, 60, 10, `rgba(201,143,38,${0.2 * hk})`); }
      txt(ctx, r[0], cols[0], yy, hi ? '28px InterB' : '28px InterM', C.ink);
      txt(ctx, r[1], cols[1], yy, hi ? '28px InterB' : '28px InterR', hi ? C.ochreD : C.ink);
      txt(ctx, r[2], cols[2], yy, hi ? '28px InterB' : '28px InterR', hi ? C.ochreD : C.ink);
    });
    // borrador listo
    const dk = sm(tt, T.TRES + 1.4, T.TRES + 1.9, eo);
    if (dk > 0) { ctx.save(); ctx.globalAlpha = enter * dk; ctx.translate(0, (1 - dk) * 40);
      const by = y + h - 140; fillRR(ctx, x + 20, by, w - 40, 126, 14, '#fbf7ef'); ctx.strokeStyle = 'rgba(201,143,38,0.6)'; ctx.lineWidth = 2; rr(ctx, x + 20, by, w - 40, 126, 14); ctx.stroke();
      txt(ctx, '✦ Borrador listo · Ferretería Andina', x + 44, by + 36, '22px InterB', C.gray);
      txt(ctx, '«Don Jaime, le confirmo la llamada del', x + 44, by + 74, 'italic 29px SSerif', C.char);
      txt(ctx, 'viernes a las 10 a. m. …»', x + 44, by + 108, 'italic 29px SSerif', C.char); ctx.restore(); }
  }
  ctx.restore();
  // cursor
  if (tt < T.DOS + 0.2) {
    const cp = sm(tt, T.UNO, T.UNO + 0.7); const cx = lerp(820, x + 340, cp), cy = lerp(1350, y + 112, cp);
    cursorArrow(ctx, cx, cy, 1.1, prog(tt, T.UNO + 0.75, T.UNO + 1.15) * (tt > T.UNO + 0.75 ? 1 : 0));
  }
  if (tt >= T.UNO && tt < T.DOS) stepLabel(ctx, tt, T.UNO, 1, 'Elija la tarea');
  if (tt >= T.DOS && tt < T.TRES) stepLabel(ctx, tt, T.DOS, 2, 'Defina la entrega');
  if (tt >= T.TRES) stepLabel(ctx, tt, T.TRES, 3, 'Aplique su criterio');
  // respuesta del comprador
  const rk = sm(t, T.CARO - 0.1, T.CARO + 0.25, back);
  if (rk > 0) {
    ctx.fillStyle = `rgba(15,14,12,${0.35 * clamp(rk)})`; ctx.fillRect(0, 0, W, H);
    ctx.save(); ctx.translate(130, 1010); ctx.scale(rk, rk);
    shadow(ctx, 40, 18, 0.6); fillRR(ctx, 0, 0, 560, 170, 34, '#fbf7ef'); noShadow(ctx);
    ctx.fillStyle = '#fbf7ef'; ctx.beginPath(); ctx.moveTo(30, 150); ctx.lineTo(10, 200); ctx.lineTo(90, 160); ctx.fill();
    txt(ctx, 'Comprador · Ferretería Andina', 36, 50, '22px InterB', C.gray);
    txt(ctx, '«Está muy caro»', 36, 128, '64px InterX', C.char); ctx.restore();
  }
}

// ---------- ESCENA 6 ----------
function shotWhatsapp(ctx, t) {
  const z = lerp(1.0, 1.04, prog(t, T.S6, DUR));
  ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2);
  ctx.drawImage(ASSET.desk, 0, 0);
  drawSheet(ctx, 330, 980, -0.1, 0.92, ASSET.sheetOld, 1);
  // teléfono grande junto a la hoja
  const px = 560, py = 880, s = 2.6;
  ctx.save(); ctx.translate(px, py); ctx.rotate(0.03); ctx.scale(s, s);
  shadow(ctx, 50, 26, 0.6); fillRR(ctx, -95, -190, 190, 380, 30, '#111110'); noShadow(ctx);
  fillRR(ctx, -86, -181, 172, 362, 24, '#e9e1d2');
  ctx.save(); rr(ctx, -86, -181, 172, 362, 24); ctx.clip();
  ctx.fillStyle = C.char3; ctx.fillRect(-86, -181, 172, 46);
  ctx.fillStyle = C.mute; ctx.beginPath(); ctx.arc(-62, -157, 10, 0, 7); ctx.fill();
  txt(ctx, 'Conocido', -45, -152, '11px InterB', C.ivory); ctx.restore();
  ctx.restore();
  ctx.restore();
  // burbuja única (capa editable)
  const bk = sm(t, T.BUBBLE, T.BUBBLE + 0.35, back);
  if (bk > 0) {
    ctx.save(); ctx.translate(360, 620); ctx.scale(bk, bk); ctx.globalAlpha = clamp(bk);
    shadow(ctx, 20, 8, 0.25); fillRR(ctx, 0, 0, 410, 160, 26, '#fbf7ef'); noShadow(ctx);
    ctx.fillStyle = '#fbf7ef'; ctx.beginPath(); ctx.moveTo(0, 30); ctx.lineTo(-18, 0); ctx.lineTo(40, 0); ctx.fill();
    txt(ctx, '«Oiga, usted que', 26, 62, '40px InterS', C.char);
    txt(ctx, 'sabe de esto…»', 26, 112, '40px InterS', C.char);
    txt(ctx, '7:42 p. m.', 392, 146, '16px InterM', C.mute, 'right'); ctx.restore();
  }
  // tres puntos
  const dk = sm(t, T.DOTS - 0.1, T.DOTS + 0.2, eo);
  if (dk > 0) { ctx.save(); ctx.translate(360, 810); ctx.globalAlpha = dk; shadow(ctx, 16, 6, 0.25); fillRR(ctx, 0, 0, 170, 80, 40, '#fbf7ef'); noShadow(ctx);
    for (let i = 0; i < 3; i++) { const ph = (t * 2.4 - i * 0.22) % 1; const a = 0.3 + 0.7 * Math.max(0, Math.sin(ph * Math.PI)); ctx.fillStyle = `rgba(201,143,38,${a})`; ctx.beginPath(); ctx.arc(46 + i * 39, 40 - a * 6, 11, 0, 7); ctx.fill(); }
    ctx.restore(); }
  // pregunta final
  const fk = sm(t, T.FINAL, T.FINAL + 0.5, eo);
  if (fk > 0) {
    ctx.fillStyle = `rgba(20,19,17,${0.9 * fk})`; ctx.fillRect(0, 0, W, H);
    ctx.save(); ctx.globalAlpha = fk; ctx.translate(0, (1 - fk) * 30);
    txt(ctx, '¿Qué le piden', 486, 800, '112px Zilla', C.ivory, 'center');
    txt(ctx, 'a usted?', 486, 920, '112px Zilla', C.ochre, 'center');
    ctx.fillStyle = C.ivory2; ctx.fillRect(436, 990, 100, 3);
    txt(ctx, 'Néstor Santos', 486, 1090, '58px Caveat', 'rgba(242,234,219,0.8)', 'center');
    ctx.restore();
  }
  // bucle: el borde de la hoja vuelve a asomar
  const lk = sm(t, DUR - 0.45, DUR, ei);
  if (lk > 0) { ctx.save(); ctx.translate(SH.cx, lerp(H + 600, H + 380, lk)); ctx.rotate(-0.04); ctx.drawImage(ASSET.sheet, -SH.w / 2, -SH.h / 2); ctx.restore(); }
}

// ---------- transición: borde de la hoja frente a la cámara ----------
function sheetWipe(ctx, t, t0, dur = 0.55) {
  const k = prog(t, t0 - dur / 2, t0 + dur / 2); if (k <= 0 || k >= 1) return;
  const y = lerp(H + 1500, -1500, eio(k));
  ctx.save(); ctx.translate(W / 2 + 40, y); ctx.rotate(-0.08); ctx.scale(2.6, 2.6); ctx.filter = 'blur(3px)';
  shadow(ctx, 60, -30, 0.5); ctx.drawImage(ASSET.sheet, -SH.w / 2, -SH.h / 2); noShadow(ctx); ctx.filter = 'none'; ctx.restore();
}

// ---------- subtítulos ----------
const SUB = { cx: 486, maxW: 740, y: 1330, font: 'InterB', size: 46, lh: 62 };
function wrapLines(ctx, text) {
  if (text.includes('||')) return text.split('||').flatMap((p) => wrapLines(ctx, p));
  ctx.font = `${SUB.size}px ${SUB.font}`;
  const given = text.split('\n');
  if (given.length <= 2 && given.every((l) => ctx.measureText(l).width <= SUB.maxW)) return [given];
  const words = flat(text).split(' '); const lines = []; let cur = '';
  for (const w of words) { const c2 = cur ? cur + ' ' + w : w; if (ctx.measureText(c2).width > SUB.maxW && cur) { lines.push(cur); cur = w; } else cur = c2; }
  if (cur) lines.push(cur);
  const cards = []; for (let i = 0; i < lines.length; i += 2) cards.push(lines.slice(i, i + 2));
  return cards;
}
let SUBCARDS = null;
function buildSubs(ctx) {
  SUBCARDS = [];
  VT.lines.forEach((l, idx) => {
    const next = VT.lines[idx + 1]; const endHold = next ? Math.min(next.start - 0.04, l.end + 0.6) : DUR;
    const cards = wrapLines(ctx, l.text); const total = cards.reduce((a, c) => a + c.join(' ').length, 0);
    let s = l.start - 0.06; const span = l.end - l.start;
    cards.forEach((c, i) => { const d = span * (c.join(' ').length / total); const e = i === cards.length - 1 ? endHold : s + d + 0.06; SUBCARDS.push({ start: s, end: e, lines: c, hl: l.hl }); s = s + d; });
  });
}
function drawSubs(ctx, t) {
  const card = SUBCARDS.find((c) => t >= c.start && t < c.end); if (!card) return;
  const a = clamp((t - card.start) / 0.08) * clamp((card.end - t) / 0.08);
  ctx.save(); ctx.globalAlpha = a; ctx.font = `${SUB.size}px ${SUB.font}`; ctx.textBaseline = 'middle';
  const n = card.lines.length; const y0 = SUB.y + (n === 1 ? SUB.lh / 2 : 0);
  // posiciones de la expresión destacada (una por bloque)
  const full = card.lines.join('\n'); let hs = -1, he = -1;
  if (card.hl) { hs = full.replace(/\n/g, ' ').toLowerCase().indexOf(card.hl.toLowerCase()); if (hs >= 0) he = hs + card.hl.length; }
  let offset = 0;
  card.lines.forEach((line, i) => {
    const lw = ctx.measureText(line).width; const y = y0 + i * SUB.lh; const x0 = SUB.cx - lw / 2;
    ctx.fillStyle = 'rgba(20,19,17,0.78)'; rr(ctx, x0 - 18, y - SUB.lh / 2 + 2, lw + 36, SUB.lh - 4, 12); ctx.fill();
    let x = x0;
    for (let ci = 0; ci < line.length; ) { // tramos de color
      const gi = offset + ci; const inH = gi >= hs && gi < he; let cj = ci + 1;
      while (cj < line.length && ((offset + cj >= hs && offset + cj < he) === inH)) cj++;
      const seg = line.slice(ci, cj); ctx.fillStyle = inH ? C.ochre : C.ivory; ctx.textAlign = 'left'; ctx.fillText(seg, x, y + 2); x += ctx.measureText(seg).width; ci = cj;
    }
    offset += line.length + 1;
  });
  ctx.restore();
}

// ---------- montaje ----------
function frame(ctx, t) {
  ctx.save();
  if (t < T.BASIC) shotTrade(ctx, t);
  else if (t < T.MATCH) shotC64(ctx, t);
  else if (t < T.DEMO) shotTrade(ctx, t);
  else if (t < T.S2) shotDemo(ctx, t);
  else if (t < T.BARATO) shotDesk2(ctx, t);
  else if (t < T.BARATO + 0.8) shotBillFlash(ctx, t);
  else if (t < T.S3) shotDesk2(ctx, t);
  else if (t < T.U1) shotDesk3(ctx, t);
  else if (t < T.U1_END) shotPushKeyboard(ctx, t);
  else if (t < T.U2) shotWhoCalls(ctx, t);
  else if (t < T.S4) shotGrabPhone(ctx, t, T.U2, null);
  else if (t < T.S5) shotChart(ctx, t);
  else if (t < T.ENTRA) shotSell(ctx, t, t >= T.CARO + 0.25);
  else if (t < T.S6) shotGrabPhone(ctx, t, T.ENTRA, 'Ferretería Andina');
  else shotWhatsapp(ctx, t);
  ctx.restore();
  // fundido por coincidencia: línea del monitor → línea de la hoja
  if (t >= T.MATCH && t < T.MATCH + 0.35) { ctx.save(); ctx.globalAlpha = 1 - prog(t, T.MATCH, T.MATCH + 0.35); shotC64(ctx, T.MATCH - 1 / FPS); ctx.restore(); }
  sheetWipe(ctx, t, T.S2);
  // acabado: viñeta + grano
  ctx.drawImage(ASSET.vig, 0, 0);
  ctx.save(); ctx.globalCompositeOperation = 'overlay'; ctx.globalAlpha = 0.09; ctx.drawImage(ASSET.grain[Math.floor(t * FPS) % 4], 0, 0, W, H); ctx.restore();
  drawSubs(ctx, t);
}

function main() {
  const args = process.argv.slice(2); const [cv, ctx] = mk(W, H); buildAssets(); buildSubs(ctx);
  if (args[0] === '--still') {
    for (let i = 1; i < args.length; i += 2) { frame(ctx, parseFloat(args[i])); fs.writeFileSync(args[i + 1], cv.toBuffer('image/png')); }
    return;
  }
  if (args[0] === '--cuts') { process.stdout.write(JSON.stringify(T)); return; }
  if (args[0] === '--subs') { process.stdout.write(JSON.stringify(SUBCARDS)); return; }
  const from = parseInt(args[args.indexOf('--from') + 1] || '0'), to = Math.min(NFR, parseInt(args[args.indexOf('--to') + 1] || String(NFR)));
  const out = process.stdout; let f = from;
  const step = () => {
    while (f < to) {
      ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.filter = 'none';
      frame(ctx, f / FPS); const buf = Buffer.from(ctx.getImageData(0, 0, W, H).data.buffer); f++;
      if (!out.write(buf)) { out.once('drain', step); return; }
    }
    out.end();
  };
  step();
}
if (require.main === module) main();
