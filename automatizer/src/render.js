// «Automatizer» — reel de 17 s, 1080×1920 @30fps, con fotos reales de Néstor en movimiento
// Uso: node src/render.js --from 0 --to 510 > raw.rgba  |  node src/render.js --still 3.2 out.png
'use strict';
const path = require('path');
const fs = require('fs');
const ROOT = path.resolve(__dirname, '..');
const REEL = path.join(ROOT, '..', 'reel');
const { createCanvas, GlobalFonts, loadImage } = require(path.join(REEL, 'node_modules', '@napi-rs/canvas'));
const F = (n) => path.join(REEL, 'fonts', n);
[['Inter-Medium.otf', 'InterM'], ['Inter-SemiBold.otf', 'InterS'], ['Inter-Bold.otf', 'InterB'], ['Inter-ExtraBold.otf', 'InterX'],
  ['ZillaSlab-Bold.ttf', 'Zilla'], ['Caveat.ttf', 'Caveat'], ['JetBrainsMono-Medium.ttf', 'Mono']].forEach(([f, a]) => GlobalFonts.registerFromPath(F(f), a));

const W = 1080, H = 1920, FPS = 30, DUR = 17.0, NFR = Math.round(DUR * FPS);
const C = { char: '#1b1a18', char2: '#262421', char3: '#34312c', ink: '#2c2925', ivory: '#f2eadb', ivory2: '#e4d8c2', ochre: '#c98f26', ochreD: '#9c6c16', gray: '#6f685e', mute: '#8d8577' };

// ---------- tiempos desde la locución ----------
const VT = JSON.parse(fs.readFileSync(path.join(ROOT, 'build', 'vo_timing.json'), 'utf8'));
const LN = Object.fromEntries(VT.lines.map((l) => [l.id, l]));
const flat = (s) => s.replace(/\n/g, ' ');
function wt(id, w) { const l = LN[id], s = flat(l.text).toLowerCase(), i = s.indexOf(w.toLowerCase()); if (i < 0) throw new Error(w); return l.start + (l.end - l.start) * i / s.length; }
const T = {
  S2: LN.b.start - 0.12, NAME: wt('b', 'automatizer') - 0.05,
  S3: LN.c.start - 0.15, COM: wt('c', 'comerciales'), ADM: wt('c', 'administrativos'),
  S4: LN.d.start - 0.12, SOLOS: wt('d', 'se hacen solos'),
  S5: LN.e.start - 0.1, CRIT: wt('e', 'el criterio'),
  S6: LN.f.start - 0.15, SIGA: wt('f', 'sígame'),
};

// ---------- utilidades ----------
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, k) => a + (b - a) * k;
const eio = (k) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
const eo = (k) => 1 - Math.pow(1 - k, 3);
const back = (k) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(k - 1, 3) + c1 * Math.pow(k - 1, 2); };
const prog = (t, a, b) => clamp((t - a) / (b - a));
const sm = (t, a, b, f = eio) => f(prog(t, a, b));
function rr(ctx, x, y, w, h, r) { r = Math.min(r, w / 2, h / 2); ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); }
function fillRR(ctx, x, y, w, h, r, f) { rr(ctx, x, y, w, h, r); ctx.fillStyle = f; ctx.fill(); }
function txt(ctx, s, x, y, font, fill, align = 'left', base = 'alphabetic') { ctx.font = font; ctx.fillStyle = fill; ctx.textAlign = align; ctx.textBaseline = base; ctx.fillText(s, x, y); }
function shadow(ctx, b, oy, a = 0.45) { ctx.shadowColor = `rgba(0,0,0,${a})`; ctx.shadowBlur = b; ctx.shadowOffsetY = oy; ctx.shadowOffsetX = 0; }
function noShadow(ctx) { ctx.shadowColor = 'transparent'; ctx.shadowBlur = 0; ctx.shadowOffsetY = 0; }
function mk(w, h) { const c = createCanvas(w, h); return [c, c.getContext('2d')]; }
function rnd(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }

const A = {};
async function assets() {
  for (const n of ['04', '14', '12', '28', '01']) A[n] = await loadImage(path.join(ROOT, 'build', 'photos', `${n}.jpg`));
  A.grain = []; for (let g = 0; g < 4; g++) { const [c, x] = mk(540, 960); const id = x.createImageData(540, 960); const r = rnd(9 + g);
    for (let i = 0; i < id.data.length; i += 4) { const v = 128 + (r() - 0.5) * 120; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; } x.putImageData(id, 0, 0); A.grain.push(c); }
  { const [c, x] = mk(W, H); const g = x.createRadialGradient(W / 2, H * 0.42, H * 0.28, W / 2, H * 0.5, H * 0.78); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,0.5)'); x.fillStyle = g; x.fillRect(0, 0, W, H); A.vig = c; }
}

// foto con movimiento de cámara (Ken Burns): escala y desplazamiento en el tiempo
function photo(ctx, img, k, z0, z1, dx0 = 0, dx1 = 0, dy0 = 0, dy1 = 0) {
  const z = lerp(z0, z1, k), iw = img.width, ih = img.height;
  const s = Math.max(W / iw, H / ih) * z, w = iw * s, h = ih * s;
  ctx.drawImage(img, (W - w) / 2 + lerp(dx0, dx1, k), (H - h) / 2 + lerp(dy0, dy1, k), w, h);
}
function scrimBottom(ctx, from = 0.45, a = 0.92) {
  const g = ctx.createLinearGradient(0, H * from, 0, H); g.addColorStop(0, 'rgba(27,26,24,0)'); g.addColorStop(0.35, `rgba(27,26,24,${a * 0.75})`); g.addColorStop(1, `rgba(27,26,24,${a})`);
  ctx.fillStyle = g; ctx.fillRect(0, H * from, W, H * (1 - from));
}
function tag(ctx, t, t0, label, y = 1060, x = 108) { // etiqueta pequeña ocre
  const k = sm(t, t0, t0 + 0.35, back); if (k <= 0) return;
  ctx.save(); ctx.globalAlpha = clamp(k); ctx.translate(x, y); ctx.scale(lerp(0.8, 1, k), lerp(0.8, 1, k));
  ctx.font = '34px InterX'; const w = ctx.measureText(label).width + 60;
  fillRR(ctx, 0, -32, w, 64, 32, C.ochre); ctx.fillStyle = C.char; ctx.beginPath(); ctx.arc(28, 0, 7, 0, 7); ctx.fill();
  txt(ctx, label, 44, 2, '34px InterX', C.char, 'left', 'middle'); ctx.restore();
}

// ---------- tomas ----------
function shot1(ctx, t) { // «Hay una profesión nueva.»
  photo(ctx, A['04'], prog(t, 0, T.S2), 1.05, 1.11, 0, 0, 40, 60);
  scrimBottom(ctx, 0.5, 0.85);
  tag(ctx, t, wt('a', 'profesión') - 0.1, 'NUEVA PROFESIÓN', 1130);
}
function shot2(ctx, t) { // «Se llama Automatizer.»
  photo(ctx, A['14'], prog(t, T.S2, T.S3), 1.12, 1.04, 0, 0, 40, 0); // retrocede: revela brazos cruzados
  scrimBottom(ctx, 0.48, 0.95);
  const word = 'AUTOMATIZER';
  ctx.save(); ctx.font = '132px Zilla'; ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
  const total = ctx.measureText(word).width; let x = 486 - total / 2;
  for (let i = 0; i < word.length; i++) {
    const ch = word[i], cw = ctx.measureText(ch).width; const k = sm(t, T.NAME + i * 0.035, T.NAME + i * 0.035 + 0.25, eo);
    if (k > 0) { ctx.globalAlpha = k; ctx.fillStyle = C.ochre; ctx.fillText(ch, x, 1180 + (1 - k) * 40); }
    x += cw;
  }
  ctx.restore();
  const lk = sm(t, T.NAME + 0.35, T.NAME + 0.8); ctx.fillStyle = C.ivory; ctx.fillRect(486 - total / 2, 1212, total * lk, 5);
}
function shot3(ctx, t) { // definición: técnico IA en automatización de procesos
  photo(ctx, A['12'], prog(t, T.S3, T.S4), 1.05, 1.13, -20, 20, -60, -100);
  const g = ctx.createLinearGradient(0, H * 0.3, 0, H); g.addColorStop(0, 'rgba(27,26,24,0)'); g.addColorStop(0.3, 'rgba(27,26,24,0.85)'); g.addColorStop(1, 'rgba(27,26,24,0.96)');
  ctx.fillStyle = g; ctx.fillRect(0, H * 0.3, W, H * 0.7);
  const k0 = sm(t, T.S3 + 0.1, T.S3 + 0.5, eo);
  ctx.save(); ctx.globalAlpha = k0; ctx.translate(0, (1 - k0) * 30);
  txt(ctx, 'Automatizer', 108, 830, '40px Zilla', C.ochre);
  txt(ctx, 'Técnico IA en automatización', 108, 896, '50px InterX', C.ivory);
  txt(ctx, 'de procesos', 108, 956, '50px InterX', C.ivory);
  ctx.restore();
  const col = (t0, x, title, items) => {
    const k = sm(t, t0 - 0.1, t0 + 0.3, back); if (k <= 0) return;
    ctx.save(); ctx.globalAlpha = clamp(k); ctx.translate(x, 1010 + (1 - k) * 30);
    shadow(ctx, 24, 10, 0.4); fillRR(ctx, 0, 0, 368, 260, 20, C.ivory); noShadow(ctx);
    fillRR(ctx, 0, 0, 368, 64, 20, C.ochre); ctx.fillStyle = C.ochre; ctx.fillRect(0, 40, 368, 24);
    txt(ctx, title, 24, 43, '28px InterX', C.char);
    items.forEach((s, i) => { const ik = sm(t, t0 + 0.15 + i * 0.12, t0 + 0.35 + i * 0.12); ctx.globalAlpha = clamp(k) * ik;
      ctx.fillStyle = C.ochreD; ctx.beginPath(); ctx.arc(32, 112 + i * 56, 6, 0, 7); ctx.fill(); txt(ctx, s, 52, 122 + i * 56, '30px InterS', C.char); });
    ctx.restore();
  };
  col(T.COM, 108, 'COMERCIAL', ['Cotizaciones', 'Seguimiento', 'CRM']);
  col(T.ADM, 496, 'ADMINISTRATIVO', ['Facturas', 'Conciliación', 'Reportes']);
}
const TASKS = [['Cotización · Ferretería Andina', 'Comercial'], ['Seguimiento · Clínica del Sol', 'Comercial'], ['Factura · Café Girón', 'Admin.'],
  ['Cotización · Textiles Lebrija', 'Comercial'], ['Conciliación · noviembre', 'Admin.'], ['Seguimiento · Mueblería Real', 'Comercial'], ['Reporte semanal de ventas', 'Admin.']];
function shot4(ctx, t) { // las tareas se hacen solas: 40 → 0 pendientes
  ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H);
  ctx.save(); ctx.globalAlpha = 0.18; photo(ctx, A['12'], 1, 1.13, 1.13, 20, 20, -100, -100); ctx.restore();
  const a = T.S4 + 0.25, b = T.SOLOS + 0.35; const p = sm(t, a, b, (k) => k);
  const n = Math.round(lerp(40, 0, p)); const zero = n === 0; const pulse = zero ? Math.sin(clamp(prog(t, b, b + 0.4)) * Math.PI) : 0;
  // contador
  ctx.save(); ctx.translate(486, 400); ctx.scale(1 + pulse * 0.08, 1 + pulse * 0.08);
  shadow(ctx, 30, 12, 0.5); fillRR(ctx, -300, -70, 600, 140, 70, zero ? C.ochre : C.char2); noShadow(ctx);
  ctx.strokeStyle = C.ochre; ctx.lineWidth = 4; rr(ctx, -300, -70, 600, 140, 70); ctx.stroke();
  txt(ctx, `${n} pendientes`, 0, 4, '68px InterX', zero ? C.char : C.ochre, 'center', 'middle'); ctx.restore();
  // lista
  const x = 108, w = 864, y0 = 540, rh = 92;
  shadow(ctx, 40, 20, 0.5); fillRR(ctx, x - 20, y0 - 30, w + 40, TASKS.length * rh + 50, 22, C.ivory); noShadow(ctx);
  TASKS.forEach(([s, kind], i) => {
    const y = y0 + i * rh + 40; const dk = sm(t, a + 0.15 + i * 0.32, a + 0.35 + i * 0.32, back);
    txt(ctx, s, x + 16, y + 10, '32px InterS', dk > 0.5 ? C.gray : C.char);
    txt(ctx, kind, x + 16, y + 44, '20px InterB', C.mute);
    if (dk > 0.5) { ctx.fillStyle = 'rgba(111,104,94,0.7)'; ctx.font = '32px InterS'; ctx.fillRect(x + 16, y - 1, ctx.measureText(s).width * clamp((dk - 0.5) * 2), 3); }
    const cx = x + w - 60; ctx.save(); ctx.translate(cx, y + 14);
    if (dk > 0) { ctx.scale(dk, dk); ctx.fillStyle = C.ochre; ctx.beginPath(); ctx.arc(0, 0, 30, 0, 7); ctx.fill();
      ctx.strokeStyle = C.char; ctx.lineWidth = 7; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(-13, 1); ctx.lineTo(-3, 11); ctx.lineTo(14, -10); ctx.stroke(); }
    else { ctx.strokeStyle = 'rgba(44,41,37,0.3)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(0, 0, 28, 0, 7); ctx.stroke(); }
    ctx.restore();
    if (i < TASKS.length - 1) { ctx.fillStyle = 'rgba(44,41,37,0.1)'; ctx.fillRect(x + 10, y + rh - 26, w - 20, 2); }
  });
}
function shot5(ctx, t) { // «Y usted pone el criterio.»
  photo(ctx, A['28'], prog(t, T.S5, T.S6), 1.04, 1.12, 0, 0, 40, 70);
  scrimBottom(ctx, 0.55, 0.85);
  tag(ctx, t, T.CRIT - 0.05, 'EL CRITERIO ES SUYO', 1160);
}
function shot6(ctx, t) { // cierre
  ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H);
  const k = sm(t, T.S6, T.S6 + 0.5, eo);
  // retrato en círculo ocre (sello de marca)
  const cx = 486, cy = 590, r = 250;
  ctx.save(); ctx.globalAlpha = k; ctx.beginPath(); ctx.arc(cx, cy, r, 0, 7); ctx.clip();
  const img = A['01'], s = (2 * r / img.width) * lerp(1.25, 1.32, prog(t, T.S6, DUR)); ctx.drawImage(img, cx - img.width * s / 2, cy - r * 1.05 - (1 - k) * 20, img.width * s, img.height * s);
  ctx.restore();
  ctx.save(); ctx.strokeStyle = C.ochre; ctx.lineWidth = 5; ctx.beginPath(); ctx.arc(cx, cy, r + 16, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * sm(t, T.S6 + 0.1, T.S6 + 0.9)); ctx.stroke(); ctx.restore();
  const k2 = sm(t, T.S6 + 0.3, T.S6 + 0.8, eo);
  ctx.save(); ctx.globalAlpha = k2; ctx.translate(0, (1 - k2) * 30);
  txt(ctx, 'AUTOMATIZER', cx, 1000, '112px Zilla', C.ochre, 'center');
  txt(ctx, 'Técnico IA en automatización de procesos', cx, 1068, '34px InterB', C.ivory, 'center');
  txt(ctx, 'comerciales y administrativos', cx, 1112, '34px InterB', C.ivory, 'center');
  ctx.restore();
  const k3 = sm(t, T.SIGA - 0.1, T.SIGA + 0.3, back);
  if (k3 > 0) { ctx.save(); ctx.globalAlpha = clamp(k3); ctx.translate(cx, 1210); ctx.scale(k3, k3);
    fillRR(ctx, -170, -40, 340, 80, 40, C.ivory); txt(ctx, 'Sígame  →', 0, 3, '38px InterX', C.char, 'center', 'middle'); ctx.restore(); }
  ctx.globalAlpha = k2; txt(ctx, 'Néstor Santos', cx, 1480, '52px Caveat', 'rgba(242,234,219,0.8)', 'center'); ctx.globalAlpha = 1;
}

// ---------- subtítulos ----------
const SUB = { cx: 486, maxW: 740, y: 1330, size: 46, lh: 62 };
function cardsFor(ctx) {
  ctx.font = `${SUB.size}px InterB`; const out = [];
  VT.lines.forEach((l, i) => { const nx = VT.lines[i + 1]; out.push({ start: l.start - 0.06, end: nx ? Math.min(nx.start - 0.04, l.end + 0.5) : DUR, lines: l.text.split('\n'), hl: l.hl }); });
  return out;
}
let SUBS;
function drawSubs(ctx, t) {
  if (t >= T.S6 + 0.3) return; // el cierre lleva su propio texto
  const c = SUBS.find((s) => t >= s.start && t < s.end); if (!c) return;
  const a = clamp((t - c.start) / 0.08) * clamp((c.end - t) / 0.08);
  ctx.save(); ctx.globalAlpha = a; ctx.font = `${SUB.size}px InterB`; ctx.textBaseline = 'middle';
  const full = c.lines.join(' '); const hs = c.hl ? full.toLowerCase().indexOf(c.hl.toLowerCase()) : -1, he = hs >= 0 ? hs + c.hl.length : -1;
  const y0 = SUB.y + (c.lines.length === 1 ? SUB.lh / 2 : 0); let off = 0;
  c.lines.forEach((line, i) => {
    let size = SUB.size; ctx.font = `${size}px InterB`; while (ctx.measureText(line).width > SUB.maxW) { size -= 2; ctx.font = `${size}px InterB`; }
    const lw = ctx.measureText(line).width, y = y0 + i * SUB.lh, x0 = SUB.cx - lw / 2;
    ctx.fillStyle = 'rgba(20,19,17,0.8)'; rr(ctx, x0 - 18, y - SUB.lh / 2 + 2, lw + 36, SUB.lh - 4, 12); ctx.fill();
    let x = x0;
    for (let ci = 0; ci < line.length;) { const inH = off + ci >= hs && off + ci < he; let cj = ci + 1; while (cj < line.length && ((off + cj >= hs && off + cj < he) === inH)) cj++;
      const seg = line.slice(ci, cj); ctx.fillStyle = inH ? C.ochre : C.ivory; ctx.textAlign = 'left'; ctx.fillText(seg, x, y + 2); x += ctx.measureText(seg).width; ci = cj; }
    off += line.length + 1;
  });
  ctx.restore();
}

// transición: barrido ocre ligado al corte
function wipe(ctx, t, t0) { const k = prog(t, t0 - 0.12, t0 + 0.12); if (k <= 0 || k >= 1) return; ctx.fillStyle = C.ochre; const x = lerp(-W * 0.3, W * 1.3, eio(k)); ctx.save(); ctx.translate(x, H / 2); ctx.rotate(0.18); ctx.fillRect(-60, -H, 120, H * 2); ctx.restore(); }

function frame(ctx, t) {
  if (t < T.S2) shot1(ctx, t); else if (t < T.S3) shot2(ctx, t); else if (t < T.S4) shot3(ctx, t);
  else if (t < T.S5) shot4(ctx, t); else if (t < T.S6) shot5(ctx, t); else shot6(ctx, t);
  for (const c of [T.S2, T.S4, T.S6]) wipe(ctx, t, c);
  ctx.drawImage(A.vig, 0, 0);
  ctx.save(); ctx.globalCompositeOperation = 'overlay'; ctx.globalAlpha = 0.08; ctx.drawImage(A.grain[Math.floor(t * FPS) % 4], 0, 0, W, H); ctx.restore();
  drawSubs(ctx, t);
  // fundido de entrada/salida para el bucle
  const f = Math.max(1 - prog(t, 0, 0.15), prog(t, DUR - 0.25, DUR)); if (f > 0) { ctx.fillStyle = `rgba(27,26,24,${f * 0.9})`; ctx.fillRect(0, 0, W, H); }
}

async function main() {
  const args = process.argv.slice(2);
  if (args[0] === '--cuts') { process.stdout.write(JSON.stringify(T)); return; }
  const [cv, ctx] = mk(W, H); await assets(); SUBS = cardsFor(ctx);
  if (args[0] === '--subs') { process.stdout.write(JSON.stringify(SUBS)); return; }
  if (args[0] === '--still') { for (let i = 1; i < args.length; i += 2) { ctx.setTransform(1, 0, 0, 1, 0, 0); frame(ctx, parseFloat(args[i])); fs.writeFileSync(args[i + 1], cv.toBuffer('image/png')); } return; }
  const from = parseInt(args[args.indexOf('--from') + 1] || '0'), to = Math.min(NFR, parseInt(args[args.indexOf('--to') + 1] || String(NFR)));
  let f = from; const out = process.stdout;
  const step = () => { while (f < to) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; frame(ctx, f / FPS); f++;
    if (!out.write(Buffer.from(ctx.getImageData(0, 0, W, H).data.buffer))) { out.once('drain', step); return; } } out.end(); };
  step();
}
main();
