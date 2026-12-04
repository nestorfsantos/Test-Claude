// «Automatizer» v2 — 17 s sin narración, textos cinéticos al ritmo (120 BPM), 1080×1920 @30fps
// Uso: node src/render_v2.js --from 0 --to 510 > raw.rgba  |  node src/render_v2.js --still 7.2 out.png
'use strict';
const path = require('path');
const fs = require('fs');
const ROOT = path.resolve(__dirname, '..');
const REEL = path.join(ROOT, '..', 'reel');
const { createCanvas, GlobalFonts, loadImage } = require(path.join(REEL, 'node_modules', '@napi-rs/canvas'));
const F = (n) => path.join(REEL, 'fonts', n);
[['Inter-Medium.otf', 'InterM'], ['Inter-SemiBold.otf', 'InterS'], ['Inter-Bold.otf', 'InterB'], ['Inter-ExtraBold.otf', 'InterX'],
  ['ZillaSlab-Bold.ttf', 'Zilla'], ['Caveat.ttf', 'Caveat']].forEach(([f, a]) => GlobalFonts.registerFromPath(F(f), a));

const W = 1080, H = 1920, FPS = 30, DUR = 17.0, NFR = Math.round(DUR * FPS);
const C = { char: '#1b1a18', char2: '#262421', char3: '#34312c', ivory: '#f2eadb', ivory2: '#e4d8c2', ochre: '#c98f26', ochreD: '#9c6c16', gray: '#6f685e', mute: '#8d8577' };
const BEAT = 0.5; // 120 BPM; compás = 2 s
// Secciones en compases (las mismas que usa src/audio_v2.py)
const S = { intro: 0, name: 2, def: 4, demand: 6, phone: 8, auto: 10, crit: 12, end: 14 };
module.exports = { S, BEAT, DUR };

// ---------- utilidades ----------
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, k) => a + (b - a) * k;
const eio = (k) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
const eo = (k) => 1 - Math.pow(1 - k, 3);
const eo5 = (k) => 1 - Math.pow(1 - k, 5);
const back = (k) => { const c1 = 2.2, c3 = c1 + 1; return 1 + c3 * Math.pow(k - 1, 3) + c1 * Math.pow(k - 1, 2); };
const prog = (t, a, b) => clamp((t - a) / (b - a));
const sm = (t, a, b, f = eio) => f(prog(t, a, b));
function rr(ctx, x, y, w, h, r) { r = Math.min(r, w / 2, h / 2); ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); }
function fillRR(ctx, x, y, w, h, r, f) { rr(ctx, x, y, w, h, r); ctx.fillStyle = f; ctx.fill(); }
function txt(ctx, s, x, y, font, fill, align = 'left', base = 'alphabetic') { ctx.font = font; ctx.fillStyle = fill; ctx.textAlign = align; ctx.textBaseline = base; ctx.fillText(s, x, y); }
function shadow(ctx, b, oy, a = 0.45) { ctx.shadowColor = `rgba(0,0,0,${a})`; ctx.shadowBlur = b; ctx.shadowOffsetY = oy; ctx.shadowOffsetX = 0; }
function noShadow(ctx) { ctx.shadowColor = 'transparent'; ctx.shadowBlur = 0; ctx.shadowOffsetY = 0; }
function mk(w, h) { const c = createCanvas(w, h); return [c, c.getContext('2d')]; }
function rnd(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
const hits = [S.name, S.def, S.demand, S.phone, S.auto, S.end]; // golpes fuertes
function impact(t) { let v = 0; for (const h of hits) { const d = t - h; if (d >= 0 && d < 0.4) v = Math.max(v, 1 - d / 0.4); } return v; }
function pulse(t) { const d = ((t % BEAT) + BEAT) % BEAT; return Math.exp(-d / 0.09); } // en cada negra

const A = {};
async function assets() {
  for (const n of ['04', '14', '12', '28', '01']) A[n] = await loadImage(path.join(ROOT, 'build', 'photos', `${n}.jpg`));
  A.grain = []; for (let g = 0; g < 4; g++) { const [c, x] = mk(540, 960); const id = x.createImageData(540, 960); const r = rnd(9 + g);
    for (let i = 0; i < id.data.length; i += 4) { const v = 128 + (r() - 0.5) * 120; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; } x.putImageData(id, 0, 0); A.grain.push(c); }
  { const [c, x] = mk(W, H); const g = x.createRadialGradient(W / 2, H * 0.42, H * 0.28, W / 2, H * 0.5, H * 0.78); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,0.55)'); x.fillStyle = g; x.fillRect(0, 0, W, H); A.vig = c; }
}
function photo(ctx, img, k, z0, z1, dx0 = 0, dx1 = 0, dy0 = 0, dy1 = 0) {
  const z = lerp(z0, z1, k), s = Math.max(W / img.width, H / img.height) * z, w = img.width * s, h = img.height * s;
  ctx.drawImage(img, (W - w) / 2 + lerp(dx0, dx1, k), (H - h) / 2 + lerp(dy0, dy1, k), w, h);
}
function scrim(ctx, from, a) { const g = ctx.createLinearGradient(0, H * from, 0, H); g.addColorStop(0, 'rgba(27,26,24,0)'); g.addColorStop(0.35, `rgba(27,26,24,${a * 0.8})`); g.addColorStop(1, `rgba(27,26,24,${a})`); ctx.fillStyle = g; ctx.fillRect(0, H * from, W, H * (1 - from)); }

// ---------- animaciones de texto ----------
// golpe: la palabra cae grande y se asienta con rebote
function slam(ctx, t, t0, s, x, y, font, fill, align = 'center', dur = 0.28) {
  const k = prog(t, t0, t0 + dur); if (t < t0) return;
  const sc = lerp(1.9, 1, eo5(k)); ctx.save(); ctx.globalAlpha = clamp(k * 3); ctx.translate(x, y); ctx.scale(sc, sc);
  if (k < 1) { ctx.shadowColor = 'rgba(201,143,38,0.6)'; ctx.shadowBlur = 40 * (1 - k); }
  txt(ctx, s, 0, 0, font, fill, align, 'middle'); ctx.restore();
}
// revelado con máscara: una barra ocre barre y deja el texto
function maskReveal(ctx, t, t0, s, x, y, font, fill, dur = 0.4) {
  if (t < t0) return; ctx.font = font; const w = ctx.measureText(s).width, h = parseInt(font) * 1.15;
  const k1 = sm(t, t0, t0 + dur * 0.5, eio), k2 = sm(t, t0 + dur * 0.5, t0 + dur, eio);
  ctx.save(); rr(ctx, x - 8, y - h / 2, (w + 16) * k1, h, 0); ctx.clip(); if (k2 > 0) txt(ctx, s, x, y, font, fill, 'left', 'middle'); ctx.restore();
  ctx.fillStyle = C.ochre; ctx.fillRect(x - 8 + (w + 16) * k2, y - h / 2, (w + 16) * (k1 - k2), h);
}
// letras en cascada desde abajo
function cascade(ctx, t, t0, s, cx, y, font, fill, step = 0.03) {
  ctx.save(); ctx.font = font; ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
  const tw = ctx.measureText(s).width; let x = cx - tw / 2;
  for (let i = 0; i < s.length; i++) { const cw = ctx.measureText(s[i]).width; const k = sm(t, t0 + i * step, t0 + i * step + 0.3, back);
    if (k > 0) { ctx.save(); ctx.globalAlpha = clamp(k * 2); ctx.translate(x + cw / 2, y + (1 - k) * 90); ctx.rotate((1 - k) * 0.3); ctx.fillStyle = fill; ctx.fillText(s[i], -cw / 2, 0); ctx.restore(); }
    x += cw; }
  ctx.restore(); return tw;
}
function chip(ctx, t, t0, label, x, y, size = 34) {
  const k = sm(t, t0, t0 + 0.3, back); if (k <= 0) return; ctx.save(); ctx.globalAlpha = clamp(k); ctx.translate(x, y); ctx.scale(k, k);
  ctx.font = `${size}px InterX`; const w = ctx.measureText(label).width + size * 1.6;
  fillRR(ctx, 0, -size, w, size * 2, size, C.ochre); txt(ctx, label, size * 0.8, 2, `${size}px InterX`, C.char, 'left', 'middle'); ctx.restore();
}

// ---------- tomas ----------
function shotIntro(ctx, t) { // HAY UNA / PROFESIÓN / NUEVA
  photo(ctx, A['04'], prog(t, 0, S.name), 1.18, 1.06, 0, 0, 60, 40);
  ctx.fillStyle = `rgba(27,26,24,${lerp(0.75, 0.25, sm(t, 0, 1.2))})`; ctx.fillRect(0, 0, W, H);
  scrim(ctx, 0.45, 0.9);
  slam(ctx, t, 0.5, 'HAY UNA', 486, 1080, '84px InterX', C.ivory);
  slam(ctx, t, 1.0, 'PROFESIÓN', 486, 1185, '120px InterX', C.ivory);
  slam(ctx, t, 1.5, 'NUEVA', 486, 1310, '140px Zilla', C.ochre);
}
function shotName(ctx, t) { // AUTOMATIZER
  photo(ctx, A['14'], prog(t, S.name, S.def), 1.14, 1.04, 0, 0, 40, 0);
  scrim(ctx, 0.45, 0.95);
  txt(ctx, 'SE LLAMA', 486, 1030, '44px InterX', C.ivory2, 'center', 'middle');
  const tw = cascade(ctx, t, S.name + 0.05, 'AUTOMATIZER', 486, 1150, '136px Zilla', C.ochre, 0.035);
  ctx.fillStyle = C.ivory; ctx.fillRect(486 - tw / 2, 1228, tw * sm(t, S.name + 0.5, S.name + 0.9), 6);
  maskReveal(ctx, t, S.name + 1.0, 'Técnico IA en automatización', 486 - tw / 2, 1300, '44px InterB', C.ivory);
}
function shotDef(ctx, t) { // procesos comerciales + administrativos
  photo(ctx, A['12'], prog(t, S.def, S.demand), 1.05, 1.13, -20, 20, -60, -100);
  const g = ctx.createLinearGradient(0, H * 0.3, 0, H); g.addColorStop(0, 'rgba(27,26,24,0)'); g.addColorStop(0.3, 'rgba(27,26,24,0.88)'); g.addColorStop(1, 'rgba(27,26,24,0.97)');
  ctx.fillStyle = g; ctx.fillRect(0, H * 0.3, W, H * 0.7);
  maskReveal(ctx, t, S.def + 0.0, 'AUTOMATIZA PROCESOS', 108, 860, '64px InterX', C.ivory);
  const col = (t0, x, title, items) => {
    const k = sm(t, t0, t0 + 0.3, back); if (k <= 0) return;
    ctx.save(); ctx.globalAlpha = clamp(k); ctx.translate(x, 940 + (1 - k) * 80);
    shadow(ctx, 24, 10, 0.4); fillRR(ctx, 0, 0, 368, 300, 20, C.ivory); noShadow(ctx);
    fillRR(ctx, 0, 0, 368, 70, 20, C.ochre); ctx.fillStyle = C.ochre; ctx.fillRect(0, 44, 368, 26);
    txt(ctx, title, 24, 47, '30px InterX', C.char);
    items.forEach((s, i) => { const ik = sm(t, t0 + 0.25 + i * BEAT / 2, t0 + 0.45 + i * BEAT / 2, back); ctx.save(); ctx.globalAlpha = clamp(k) * clamp(ik); ctx.translate((1 - ik) * 40, 0);
      ctx.fillStyle = C.ochreD; ctx.beginPath(); ctx.arc(32, 124 + i * 60, 7, 0, 7); ctx.fill(); txt(ctx, s, 54, 135 + i * 60, '33px InterS', C.char); ctx.restore(); });
    ctx.restore();
  };
  col(S.def + 0.5, 108, 'COMERCIALES', ['Cotizaciones', 'Seguimiento', 'CRM']);
  col(S.def + 1.0, 496, 'ADMINISTRATIVOS', ['Facturas', 'Conciliación', 'Reportes']);
}
const JOBS = [['Distribuidora', 'Ventas y cotizaciones'], ['Clínica', 'Agenda y facturación'], ['Ferretería', 'Seguimiento comercial'],
  ['Constructora', 'Reportes administrativos'], ['Hotel', 'Reservas y cobros'], ['Agencia', 'CRM y propuestas']];
function jobCard(ctx, j, x, y, rot, k) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.globalAlpha = clamp(k * 2);
  shadow(ctx, 24, 12, 0.5); fillRR(ctx, -380, -58, 760, 116, 18, C.ivory); noShadow(ctx);
  fillRR(ctx, -380, -58, 14, 116, 7, C.ochre);
  txt(ctx, 'SE BUSCA', -344, -14, '22px InterX', C.ochreD);
  txt(ctx, 'Automatizer', -344, 34, '46px Zilla', C.char);
  txt(ctx, j[0], 348, -10, '30px InterB', C.char, 'right');
  txt(ctx, j[1], 348, 30, '24px InterM', C.gray, 'right');
  ctx.restore();
}
function shotDemand(ctx, t) { // la más buscada: vacantes que llegan al ritmo
  ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H);
  ctx.save(); ctx.globalAlpha = 0.16; photo(ctx, A['01'], prog(t, S.demand, S.phone), 1.1, 1.18); ctx.restore();
  // retícula sutil
  ctx.strokeStyle = 'rgba(242,234,219,0.05)'; ctx.lineWidth = 2; for (let y = 0; y < H; y += 80) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
  slam(ctx, t, S.demand, 'LA PROFESIÓN', 486, 360, '76px InterX', C.ivory);
  slam(ctx, t, S.demand + BEAT, 'MÁS BUSCADA', 486, 455, '96px Zilla', C.ochre);
  txt(ctx, 'por los negocios hoy', 486, 540, '40px InterB', `rgba(228,216,194,${sm(t, S.demand + 2 * BEAT, S.demand + 2.6 * BEAT)})`, 'center', 'middle');
  JOBS.forEach((j, i) => {
    const t0 = S.demand + 0.75 + i * BEAT * 0.5; const k = sm(t, t0, t0 + 0.28, eo5); if (k <= 0) return;
    const fromL = i % 2 === 0; const x = lerp(fromL ? -500 : W + 500, 486 + (fromL ? -14 : 14), k);
    const y = 690 + i * 128; const rot = lerp(fromL ? -0.35 : 0.35, (fromL ? -1 : 1) * (0.02 + i * 0.006), k);
    jobCard(ctx, j, x, y + (1 - k) * 40, rot, k);
  });
}
const NOTIS = [['Nueva vacante', 'Se necesita Automatizer en su ciudad'], ['Mensaje', '«¿Usted automatiza procesos? Necesitamos uno»'],
  ['Nueva vacante', 'Automatizer · área comercial'], ['Mensaje', '«Le vimos el perfil. ¿Hablamos?»'], ['Nueva vacante', 'Automatizer · administración']];
function shotPhone(ctx, t) { // avisos que no paran
  ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H);
  const z = lerp(1.0, 1.06, prog(t, S.phone, S.auto)); ctx.save(); ctx.translate(486, 900); ctx.scale(z, z); ctx.translate(-486, -900);
  const px = 486, py = 900, pw = 640, ph = 1180;
  shadow(ctx, 60, 30, 0.6); fillRR(ctx, px - pw / 2, py - ph / 2, pw, ph, 70, '#0e0d0c'); noShadow(ctx);
  fillRR(ctx, px - pw / 2 + 18, py - ph / 2 + 18, pw - 36, ph - 36, 56, '#2a2724');
  fillRR(ctx, px - 70, py - ph / 2 + 36, 140, 34, 17, '#0e0d0c');
  txt(ctx, '5:00', px, py - ph / 2 + 220, '150px InterB', C.ivory, 'center');
  txt(ctx, 'viernes', px, py - ph / 2 + 275, '34px InterM', C.ivory2, 'center');
  NOTIS.forEach((n, i) => {
    const t0 = S.phone + 0.25 + i * BEAT * 0.6; const k = sm(t, t0, t0 + 0.25, back); if (k <= 0) return;
    const y = py - ph / 2 + 340 + i * 150; ctx.save(); ctx.globalAlpha = clamp(k); ctx.translate(px, y + (1 - k) * -60); ctx.scale(lerp(0.9, 1, k), lerp(0.9, 1, k));
    shadow(ctx, 20, 8, 0.4); fillRR(ctx, -280, 0, 560, 130, 28, 'rgba(242,234,219,0.96)'); noShadow(ctx);
    fillRR(ctx, -256, 24, 44, 44, 12, n[0] === 'Mensaje' ? C.char3 : C.ochre);
    txt(ctx, n[0].toUpperCase(), -196, 52, '20px InterX', n[0] === 'Mensaje' ? C.gray : C.ochreD);
    txt(ctx, 'ahora', 256, 52, '20px InterM', C.mute, 'right');
    ctx.font = '26px InterS'; let s = n[1]; while (ctx.measureText(s).width > 500) s = s.slice(0, -2) + '…';
    txt(ctx, s, -256, 100, '26px InterS', C.char);
    ctx.restore();
  });
  ctx.restore();
  const bk = sm(t, S.phone + 1.4, S.phone + 1.7, back);
  if (bk > 0) { ctx.save(); ctx.translate(820, 400); ctx.scale(bk, bk); ctx.fillStyle = C.ochre; ctx.beginPath(); ctx.arc(0, 0, 70, 0, 7); ctx.fill(); txt(ctx, '+99', 0, 4, '50px InterX', C.char, 'center', 'middle'); ctx.restore(); }
}
const TASKS = [['Cotizaciones', 'Comercial'], ['Seguimiento', 'Comercial'], ['Facturas', 'Administrativo'], ['Conciliación', 'Administrativo'], ['Reportes', 'Administrativo']];
function shotAuto(ctx, t) { // 40 → 0 pendientes, al ritmo
  ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H);
  ctx.save(); ctx.globalAlpha = 0.16; photo(ctx, A['12'], 1, 1.13, 1.13, 20, 20, -100, -100); ctx.restore();
  const a = S.auto + 0.1, b = S.auto + 1.5; const n = Math.round(lerp(40, 0, sm(t, a, b, (k) => k))); const zero = n === 0;
  const pz = zero ? Math.sin(clamp(prog(t, b, b + 0.3)) * Math.PI) : 0;
  ctx.save(); ctx.translate(486, 400); ctx.scale(1 + pz * 0.12, 1 + pz * 0.12);
  shadow(ctx, 30, 12, 0.5); fillRR(ctx, -320, -80, 640, 160, 80, zero ? C.ochre : C.char2); noShadow(ctx);
  ctx.strokeStyle = C.ochre; ctx.lineWidth = 5; rr(ctx, -320, -80, 640, 160, 80); ctx.stroke();
  txt(ctx, `${n} pendientes`, 0, 4, '76px InterX', zero ? C.char : C.ochre, 'center', 'middle'); ctx.restore();
  const x = 108, w = 864, y0 = 560, rh = 116;
  shadow(ctx, 40, 20, 0.5); fillRR(ctx, x - 20, y0 - 30, w + 40, TASKS.length * rh + 40, 22, C.ivory); noShadow(ctx);
  TASKS.forEach(([s, kind], i) => {
    const y = y0 + i * rh + 50; const dk = sm(t, a + i * BEAT * 0.6, a + i * BEAT * 0.6 + 0.2, back);
    txt(ctx, s, x + 20, y + 10, '44px InterX', dk > 0.5 ? C.gray : C.char); txt(ctx, kind, x + 20, y + 46, '22px InterB', C.mute);
    if (dk > 0.5) { ctx.font = '44px InterX'; ctx.fillStyle = 'rgba(111,104,94,0.8)'; ctx.fillRect(x + 20, y - 4, ctx.measureText(s).width * clamp((dk - 0.5) * 2), 4); }
    ctx.save(); ctx.translate(x + w - 64, y + 14);
    if (dk > 0) { ctx.scale(dk, dk); ctx.fillStyle = C.ochre; ctx.beginPath(); ctx.arc(0, 0, 36, 0, 7); ctx.fill(); ctx.strokeStyle = C.char; ctx.lineWidth = 8; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(-15, 1); ctx.lineTo(-4, 13); ctx.lineTo(16, -12); ctx.stroke(); }
    else { ctx.strokeStyle = 'rgba(44,41,37,0.3)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(0, 0, 34, 0, 7); ctx.stroke(); }
    ctx.restore();
  });
  slam(ctx, t, b + 0.1, 'SE HACEN SOLOS', 486, 1300, '84px InterX', C.ochre);
}
function shotCrit(ctx, t) { // EL CRITERIO ES SUYO (corte de la batería, sube la tensión)
  photo(ctx, A['28'], prog(t, S.crit, S.end), 1.04, 1.14, 0, 0, 40, 80);
  scrim(ctx, 0.5, 0.9);
  maskReveal(ctx, t, S.crit + 0.2, 'LA IA HACE EL TRABAJO.', 108, 1090, '54px InterX', C.ivory);
  maskReveal(ctx, t, S.crit + 0.9, 'EL CRITERIO', 108, 1185, '92px Zilla', C.ochre);
  maskReveal(ctx, t, S.crit + 1.25, 'ES SUYO.', 108, 1280, '92px Zilla', C.ochre);
}
function shotEnd(ctx, t) {
  ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H);
  const k = sm(t, S.end, S.end + 0.4, eo5), cx = 486, cy = 560, r = 240;
  ctx.save(); ctx.globalAlpha = k; ctx.beginPath(); ctx.arc(cx, cy, r * lerp(0.6, 1, k), 0, 7); ctx.clip();
  const img = A['01'], s = (2 * r / img.width) * lerp(1.25, 1.33, prog(t, S.end, DUR)); ctx.drawImage(img, cx - img.width * s / 2, cy - r * 1.05, img.width * s, img.height * s); ctx.restore();
  ctx.strokeStyle = C.ochre; ctx.lineWidth = 6; ctx.beginPath(); ctx.arc(cx, cy, r + 18, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * sm(t, S.end, S.end + 0.8)); ctx.stroke();
  for (let i = 0; i < 3; i++) { const rk = prog(t, S.end + i * BEAT, S.end + i * BEAT + 0.8); if (rk > 0 && rk < 1) { ctx.strokeStyle = `rgba(201,143,38,${0.5 * (1 - rk)})`; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(cx, cy, r + 18 + rk * 160, 0, 7); ctx.stroke(); } }
  cascade(ctx, t, S.end + 0.25, 'AUTOMATIZER', cx, 945, '120px Zilla', C.ochre, 0.03);
  maskReveal(ctx, t, S.end + 0.7, 'Técnico IA en automatización de procesos', 486 - 345, 1030, '33px InterB', C.ivory, 0.45);
  maskReveal(ctx, t, S.end + 0.9, 'comerciales y administrativos', 486 - 255, 1076, '33px InterB', C.ivory, 0.45);
  const k3 = sm(t, S.end + 1.25, S.end + 1.55, back);
  if (k3 > 0) { const p = 1 + 0.04 * pulse(t); ctx.save(); ctx.globalAlpha = clamp(k3); ctx.translate(cx, 1200); ctx.scale(k3 * p, k3 * p);
    fillRR(ctx, -190, -46, 380, 92, 46, C.ochre); txt(ctx, 'SÍGAME  →', 0, 3, '42px InterX', C.char, 'center', 'middle'); ctx.restore(); }
  ctx.globalAlpha = sm(t, S.end + 1.5, S.end + 1.9); txt(ctx, 'Néstor Santos', cx, 1360, '58px Caveat', 'rgba(242,234,219,0.85)', 'center'); ctx.globalAlpha = 1;
}

function frame(ctx, t) {
  // sacudida de cámara en los golpes
  const im = impact(t); const sx = (Math.sin(t * 91) * 14) * im, sy = (Math.cos(t * 77) * 14) * im;
  ctx.save(); ctx.translate(sx, sy); if (im > 0) { ctx.translate(W / 2, H / 2); ctx.scale(1 + im * 0.03, 1 + im * 0.03); ctx.translate(-W / 2, -H / 2); }
  if (t < S.name) shotIntro(ctx, t); else if (t < S.def) shotName(ctx, t); else if (t < S.demand) shotDef(ctx, t);
  else if (t < S.phone) shotDemand(ctx, t); else if (t < S.auto) shotPhone(ctx, t); else if (t < S.crit) shotAuto(ctx, t);
  else if (t < S.end) shotCrit(ctx, t); else shotEnd(ctx, t);
  ctx.restore();
  // destello en los golpes
  for (const h of hits) { const d = t - h; if (d >= 0 && d < 0.1) { ctx.fillStyle = `rgba(242,234,219,${0.55 * (1 - d / 0.1)})`; ctx.fillRect(0, 0, W, H); } }
  // barrido ocre antes de cada golpe
  for (const h of hits) { const k = prog(t, h - 0.13, h); if (k > 0 && k < 1) { ctx.save(); ctx.translate(lerp(-W * 0.4, W * 1.4, eio(k)), H / 2); ctx.rotate(0.2); ctx.fillStyle = C.ochre; ctx.fillRect(-90, -H, 180, H * 2); ctx.restore(); } }
  ctx.drawImage(A.vig, 0, 0);
  ctx.save(); ctx.globalCompositeOperation = 'overlay'; ctx.globalAlpha = 0.09; ctx.drawImage(A.grain[Math.floor(t * FPS) % 4], 0, 0, W, H); ctx.restore();
  const f = Math.max(1 - prog(t, 0, 0.12), prog(t, DUR - 0.3, DUR)); if (f > 0) { ctx.fillStyle = `rgba(27,26,24,${f})`; ctx.fillRect(0, 0, W, H); }
}

async function main() {
  const args = process.argv.slice(2); const [cv, ctx] = mk(W, H); await assets();
  if (args[0] === '--still') { for (let i = 1; i < args.length; i += 2) { ctx.setTransform(1, 0, 0, 1, 0, 0); frame(ctx, parseFloat(args[i])); fs.writeFileSync(args[i + 1], cv.toBuffer('image/png')); } return; }
  const from = parseInt(args[args.indexOf('--from') + 1] || '0'), to = Math.min(NFR, parseInt(args[args.indexOf('--to') + 1] || String(NFR)));
  let f = from; const out = process.stdout;
  const step = () => { while (f < to) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; frame(ctx, f / FPS); f++;
    if (!out.write(Buffer.from(ctx.getImageData(0, 0, W, H).data.buffer))) { out.once('drain', step); return; } } out.end(); };
  step();
}
if (require.main === module) main();
