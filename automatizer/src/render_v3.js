// Archivo generado por build_v3.sh: cabecera de render_v2.js + src/v3_shots.js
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

const W = 1080, H = 1920, FPS = 30, DUR = 45.0, NFR = Math.round(DUR * FPS);
const C = { char: '#1b1a18', char2: '#262421', char3: '#34312c', ivory: '#f2eadb', ivory2: '#e4d8c2', ochre: '#c98f26', ochreD: '#9c6c16', gray: '#6f685e', mute: '#8d8577' };
const BEAT = 0.5; // 120 BPM; compás = 2 s
// Secciones en compases (las mismas que usa src/audio_v2.py)
const S = { intro: 0, name: 2, def: 4, demand: 6, phone: 8, auto: 10, crit: 12, end: 14 };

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
  for (const n of ['23', '09', '25', '18', '04', '14', '12', '28', '01']) A[n] = await loadImage(path.join(ROOT, 'build', 'photos', `${n}.jpg`));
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


// ================== «Automatizer» v3 — estructura Save the Cat (45 s) ==================
// Género: Golden Fleece. Tema: «Nadie compra demos: compran trabajo terminado».
// Beats en segundos (compás de 2 s a 120 BPM; los mismos que usa src/audio_v3.py)
const B3 = { open: 0, theme: 4, setup: 6, catalyst: 10, debate: 13, break2: 16, bstory: 18, fun: 20, mid: 28, bad: 30, dark: 34, break3: 36, finale: 38, final: 43 };

function center2(ctx, t, t0, l1, l2, y, f1, f2, c1 = C.ivory, c2 = C.ochre) {
  slam(ctx, t, t0, l1, 486, y, f1, c1); if (l2) slam(ctx, t, t0 + BEAT, l2, 486, y + parseInt(f2) * 1.1, f2, c2);
}
function photoShot(ctx, t, img, a, b, z0, z1, dy0 = 30, dy1 = 60, scrimFrom = 0.45) {
  photo(ctx, A[img], prog(t, a, b), z0, z1, 0, 0, dy0, dy1); scrim(ctx, scrimFrom, 0.93);
}
// 1. Imagen inicial: el héroe antes
function bOpen(ctx, t) {
  photoShot(ctx, t, '23', 0, B3.theme, 1.12, 1.04);
  ctx.fillStyle = `rgba(27,26,24,${lerp(0.7, 0.15, sm(t, 0, 1.5))})`; ctx.fillRect(0, 0, W, H);
  center2(ctx, t, 0.5, '20 AÑOS', 'DE EXPERIENCIA.', 1050, '110px InterX', '74px InterX', C.ivory, C.ivory);
  maskReveal(ctx, t, 2.4, 'Y sigue ganando poco.', 486 - 300, 1290, '56px Zilla', C.ochre);
}
// 2. Tema planteado (alguien lo dice; el héroe aún no lo entiende)
function quoteCard(ctx, t, t0, hiK = 0) {
  const k = sm(t, t0, t0 + 0.35, back); if (k <= 0) return;
  ctx.save(); ctx.globalAlpha = clamp(k); ctx.translate(486, 860); ctx.rotate(lerp(-0.12, -0.02, k)); ctx.scale(lerp(0.8, 1, k), lerp(0.8, 1, k));
  shadow(ctx, 50, 24, 0.55); fillRR(ctx, -400, -250, 800, 500, 14, C.ivory); noShadow(ctx);
  txt(ctx, '“', -350, -90, '220px Zilla', C.ochre);
  txt(ctx, 'Nadie compra demos.', -330, -40, '62px Zilla', C.char);
  txt(ctx, 'Compran trabajo', -330, 50, '62px Zilla', hiK > 0 ? C.ochreD : C.char);
  txt(ctx, 'terminado.', -330, 130, '62px Zilla', hiK > 0 ? C.ochreD : C.char);
  if (hiK > 0) { ctx.fillStyle = C.ochre; ctx.font = '62px Zilla'; ctx.fillRect(-330, 146, ctx.measureText('terminado.').width * hiK, 8); }
  txt(ctx, '— Un cliente, hace años', -330, 210, '28px InterM', C.gray);
  ctx.restore();
}
function bTheme(ctx, t) {
  ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H);
  ctx.save(); ctx.globalAlpha = 0.18; photo(ctx, A['23'], 1, 1.04, 1.04, 0, 0, 60, 60); ctx.restore();
  quoteCard(ctx, t, B3.theme + 0.1);
}
// 3. Planteamiento: todos quieren hacer dinero con IA; el miedo del héroe
const HYPE = ['Gane dinero con IA en 7 días', '100 prompts que venden solos', 'La IA lo va a reemplazar', 'Curso: hágase rico con IA', 'Su trabajo tiene los días contados', 'Otro curso de IA más'];
function bSetup(ctx, t) {
  photoShot(ctx, t, '09', B3.setup, B3.catalyst, 1.08, 1.16, 0, 0, 0.35);
  ctx.fillStyle = 'rgba(27,26,24,0.45)'; ctx.fillRect(0, 0, W, H);
  // ruido: tarjetas de «hype» que bajan
  HYPE.forEach((s, i) => {
    const t0 = B3.setup + i * 0.28; const k = prog(t, t0, t0 + 2.4); if (k <= 0 || k >= 1) return;
    const y = lerp(200, 1500, k) + (i % 2) * 40, x = 486 + (i % 2 ? 90 : -90) + Math.sin(i * 3) * 30;
    ctx.save(); ctx.globalAlpha = Math.sin(k * Math.PI) * 0.92; ctx.translate(x, y); ctx.rotate((i % 2 ? 1 : -1) * 0.06);
    ctx.font = '34px InterB'; const w = ctx.measureText(s).width + 60; fillRR(ctx, -w / 2, -40, w, 80, 16, 'rgba(242,234,219,0.93)');
    txt(ctx, s, 0, 2, '34px InterB', C.char3, 'center', 'middle'); ctx.restore();
  });
  const k2 = sm(t, B3.setup + 2.0, B3.setup + 2.3);
  if (k2 > 0) { ctx.fillStyle = `rgba(27,26,24,${0.75 * k2})`; ctx.fillRect(0, 0, W, H); }
  slam(ctx, t, B3.setup + 2.0, '¿Y si la IA', 486, 840, '92px InterX', C.ivory);
  slam(ctx, t, B3.setup + 2.5, 'me deja sin trabajo?', 486, 950, '72px InterX', C.ivory);
  maskReveal(ctx, t, B3.setup + 3.1, '¿Cómo sostengo a mi familia?', 486 - 340, 1100, '50px Zilla', C.ochre);
}
// 4. Catalizador: el cliente en apuros
function phoneFrame(ctx, px, py, pw, ph) {
  shadow(ctx, 60, 30, 0.6); fillRR(ctx, px - pw / 2, py - ph / 2, pw, ph, 70, '#0e0d0c'); noShadow(ctx);
  fillRR(ctx, px - pw / 2 + 18, py - ph / 2 + 18, pw - 36, ph - 36, 56, '#e9e1d2');
  fillRR(ctx, px - pw / 2 + 18, py - ph / 2 + 18, pw - 36, 130, 56, C.char3); ctx.fillStyle = C.char3; ctx.fillRect(px - pw / 2 + 18, py - ph / 2 + 100, pw - 36, 48);
  ctx.fillStyle = C.mute; ctx.beginPath(); ctx.arc(px - pw / 2 + 80, py - ph / 2 + 100, 26, 0, 7); ctx.fill();
  txt(ctx, 'Don Jaime · Ferretería', px - pw / 2 + 124, py - ph / 2 + 110, '30px InterB', C.ivory);
}
function bubble(ctx, t, t0, lines, x, y, w, mine = false) {
  const k = sm(t, t0, t0 + 0.3, back); if (k <= 0) return;
  const h = 36 + lines.length * 46; ctx.save(); ctx.globalAlpha = clamp(k); ctx.translate(x + (mine ? w : 0), y); ctx.scale(k, k); ctx.translate(mine ? -w : 0, 0);
  shadow(ctx, 12, 4, 0.2); fillRR(ctx, 0, 0, w, h, 26, mine ? C.ochre : '#fbf7ef'); noShadow(ctx);
  lines.forEach((l, i) => txt(ctx, l, 26, 56 + i * 46, '34px InterS', C.char)); ctx.restore();
}
function bCatalyst(ctx, t) {
  ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H);
  const z = lerp(1.0, 1.05, prog(t, B3.catalyst, B3.debate)); ctx.save(); ctx.translate(486, 880); ctx.scale(z, z); ctx.translate(-486, -880);
  phoneFrame(ctx, 486, 880, 700, 1240);
  bubble(ctx, t, B3.catalyst + 0.2, ['Don Néstor, este mes', 'no me alcanza para pagar.'], 170, 470, 560);
  bubble(ctx, t, B3.catalyst + 1.0, ['Tengo 40 cuentas por cobrar', 'y nadie que las cobre.'], 170, 640, 600);
  bubble(ctx, t, B3.catalyst + 1.9, ['No tengo con qué', 'pagarle a nadie…'], 170, 810, 480);
  ctx.restore();
  chip(ctx, t, B3.catalyst + 1.2, '40 POR COBRAR', 300, 1330, 40);
}
// 5. Debate
function bDebate(ctx, t) {
  photoShot(ctx, t, '25', B3.debate, B3.break2, 1.04, 1.12, 20, 50);
  const qs = [['¿Gratis?', 0.2], ['¿Sin tiempo?', 0.9], ['¿Sin recursos?', 1.6]];
  qs.forEach(([s, d], i) => slam(ctx, t, B3.debate + d, s, 486, 1020 + i * 120, '96px InterX', i === 2 ? C.ochre : C.ivory));
}
// 6. Paso al acto 2 (y el momento «Save the Cat»: lo ayuda gratis)
function bBreak2(ctx, t) {
  photoShot(ctx, t, '04', B3.break2, B3.bstory, 1.12, 1.05, 50, 40);
  slam(ctx, t, B3.break2 + 0.1, 'LO VOY A', 486, 1080, '96px InterX', C.ivory);
  slam(ctx, t, B3.break2 + 0.6, 'AYUDAR.', 486, 1200, '150px Zilla', C.ochre);
}
// 7. Historia B: la relación con el cliente
function bBStory(ctx, t) {
  ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H);
  phoneFrame(ctx, 486, 880, 700, 1240);
  bubble(ctx, t, B3.bstory - 0.4, ['Tengo 40 cuentas por cobrar', 'y nadie que las cobre.'], 170, 470, 600);
  bubble(ctx, t, B3.bstory + 0.1, ['Tranquilo, Don Jaime.', 'Yo me encargo. Sin costo.'], 310, 660, 560, true);
  bubble(ctx, t, B3.bstory + 1.0, ['¿En serio? Gracias. 🙏'.replace(' 🙏', '')], 170, 830, 420);
}
// 8. Diversión y juegos: la IA cobra las 40 cuentas
function bFun(ctx, t) {
  ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H);
  ctx.save(); ctx.globalAlpha = 0.14; photo(ctx, A['12'], 1, 1.13, 1.13, 20, 20, -100, -100); ctx.restore();
  const a = B3.fun + 0.6, b = B3.mid - 0.5;
  const done = (i) => a + (b - a) * (((i * 17) % 40) / 40);
  const n = 40 - Array.from({ length: 40 }, (_, i) => i).filter((i) => t >= done(i)).length;
  // encabezado
  txt(ctx, 'CUENTAS POR COBRAR', 486, 330, '44px InterX', C.ivory2, 'center', 'middle');
  const zero = n === 0; ctx.save(); ctx.translate(486, 430);
  fillRR(ctx, -240, -60, 480, 120, 60, zero ? C.ochre : C.char2); ctx.strokeStyle = C.ochre; ctx.lineWidth = 4; rr(ctx, -240, -60, 480, 120, 60); ctx.stroke();
  txt(ctx, String(n), 0, 4, '88px InterX', zero ? C.char : C.ochre, 'center', 'middle'); ctx.restore();
  // rejilla 5×8
  const gx = 120, gy = 540, cw = 160, ch = 80, gap = 8;
  for (let i = 0; i < 40; i++) {
    const c = i % 5, r = Math.floor(i / 5), x = gx + c * (cw + gap), y = gy + r * (ch + gap);
    const k = sm(t, done(i), done(i) + 0.18, back);
    fillRR(ctx, x, y, cw, ch, 10, k > 0.5 ? C.ochre : C.char3);
    if (k > 0.5) txt(ctx, '✓ COBRADA', x + cw / 2, y + ch / 2 + 2, '22px InterX', C.char, 'center', 'middle');
    else txt(ctx, `$${(1 + (i * 7) % 9)}${(i * 3) % 10}0.000`, x + cw / 2, y + ch / 2 + 2, '22px InterB', C.ivory2, 'center', 'middle');
  }
  // qué hace la IA (etiquetas por compás)
  const steps = [['La IA revisa fechas', B3.fun + 0.5], ['Prepara recordatorios', B3.fun + 2.5], ['Envía y hace seguimiento', B3.fun + 4.5]];
  steps.forEach(([s, t0], i) => { const nxt = steps[i + 1] ? steps[i + 1][1] : B3.mid; if (t >= t0 && t < nxt) chip(ctx, t, t0, s, 486 - 280, 1320, 38); });
}
// 9. Punto medio: falsa victoria
function bMid(ctx, t) {
  photoShot(ctx, t, '28', B3.mid, B3.bad, 1.05, 1.1, 40, 60);
  slam(ctx, t, B3.mid + 0.05, 'EL CLIENTE', 486, 1100, '86px InterX', C.ivory);
  slam(ctx, t, B3.mid + 0.5, 'AL DÍA.', 486, 1225, '150px Zilla', C.ochre);
}
// 10. Los malos se acercan: deudas y altos costos (las del héroe)
const BILLS = [['Arriendo', 'Vence hoy'], ['Tarjeta de crédito', 'En mora'], ['Servicios', 'Vence hoy'], ['Colegio', 'Pendiente']];
function bBad(ctx, t) {
  ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H);
  ctx.save(); ctx.globalAlpha = 0.25; photo(ctx, A['25'], 1, 1.1, 1.1); ctx.restore();
  slam(ctx, t, B3.bad + 0.1, '¿Y LAS SUYAS?', 486, 380, '92px InterX', C.ivory);
  BILLS.forEach(([a, b], i) => {
    const t0 = B3.bad + 0.7 + i * 0.6; const k = sm(t, t0, t0 + 0.3, eo5); if (k <= 0) return;
    const y = lerp(-300, 640 + i * 150, k), rot = (i % 2 ? 1 : -1) * (0.05 + i * 0.02);
    ctx.save(); ctx.translate(486 + (i % 2 ? 40 : -40), y); ctx.rotate(rot);
    shadow(ctx, 30, 14, 0.5); fillRR(ctx, -340, -70, 680, 140, 10, C.ivory); noShadow(ctx);
    ctx.setLineDash([8, 8]); ctx.strokeStyle = 'rgba(44,41,37,0.3)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(150, -60); ctx.lineTo(150, 60); ctx.stroke(); ctx.setLineDash([]);
    txt(ctx, a, -300, 10, '44px InterX', C.char, 'left', 'middle');
    txt(ctx, b.toUpperCase(), 250, 10, '28px InterX', C.ochreD, 'center', 'middle');
    ctx.restore();
  });
}
// 11. Todo está perdido / noche oscura
function bDark(ctx, t) {
  photo(ctx, A['18'], prog(t, B3.dark, B3.break3), 1.02, 1.08, 0, 0, 20, 40);
  ctx.fillStyle = 'rgba(10,10,9,0.35)'; ctx.fillRect(0, 0, W, H); scrim(ctx, 0.5, 0.95);
  maskReveal(ctx, t, B3.dark + 0.2, 'Lo hizo gratis.', 486 - 210, 1130, '64px Zilla', C.ivory, 0.5);
  maskReveal(ctx, t, B3.dark + 1.0, '¿Y a usted quién le paga?', 486 - 330, 1230, '52px InterX', C.ochre, 0.5);
}
// 12. Paso al acto 3: el tema vuelve y ahora lo entiende
function bBreak3(ctx, t) {
  ctx.fillStyle = C.char; ctx.fillRect(0, 0, W, H);
  quoteCard(ctx, t, B3.break3 - 0.3, sm(t, B3.break3 + 0.6, B3.break3 + 1.2));
  slam(ctx, t, B3.break3 + 1.2, 'ESO ES UNA PROFESIÓN.', 486, 1300, '62px InterX', C.ochre);
}
// 13. Final: nace el Automatizer
const JOBS3 = ['Distribuidora', 'Clínica', 'Ferretería', 'Constructora'];
function bFinale(ctx, t) {
  photoShot(ctx, t, '14', B3.finale, B3.final, 1.14, 1.04, 40, 0, 0.42);
  txt(ctx, 'SE LLAMA', 486, 980, '44px InterX', `rgba(228,216,194,${sm(t, B3.finale, B3.finale + 0.3)})`, 'center', 'middle');
  const tw = cascade(ctx, t, B3.finale + 0.1, 'AUTOMATIZER', 486, 1100, '136px Zilla', C.ochre, 0.035);
  ctx.fillStyle = C.ivory; ctx.fillRect(486 - tw / 2, 1178, tw * sm(t, B3.finale + 0.6, B3.finale + 1.0), 6);
  maskReveal(ctx, t, B3.finale + 1.0, 'Técnico IA en automatización de procesos', 486 - tw / 2, 1240, '33px InterB', C.ivory);
  maskReveal(ctx, t, B3.finale + 1.3, 'comerciales y administrativos', 486 - tw / 2, 1285, '33px InterB', C.ivory);
  // la demanda: fichas «SE BUSCA» que cruzan arriba
  JOBS3.forEach((j, i) => { const t0 = B3.finale + 2.2 + i * 0.5; const k = prog(t, t0, t0 + 1.4); if (k <= 0 || k >= 1) return;
    const x = lerp(i % 2 ? W + 420 : -420, i % 2 ? -420 : W + 420, k), y = 330 + i * 30;
    ctx.save(); ctx.translate(x, y); ctx.rotate(i % 2 ? 0.05 : -0.05); shadow(ctx, 20, 8, 0.4); fillRR(ctx, -380, -50, 760, 100, 16, C.ivory); noShadow(ctx);
    fillRR(ctx, -380, -50, 12, 100, 6, C.ochre); txt(ctx, 'SE BUSCA Automatizer', -350, 10, '34px InterX', C.char, 'left', 'middle'); txt(ctx, j, 355, 10, '28px InterM', C.gray, 'right', 'middle'); ctx.restore(); });
}
// 14. Imagen final: el héroe después
function bFinal(ctx, t) {
  photoShot(ctx, t, '28', B3.final, DUR, 1.08, 1.02, 40, 30, 0.42);
  maskReveal(ctx, t, B3.final + 0.1, 'Su experiencia,', 486 - 300, 1090, '64px Zilla', C.ivory, 0.4);
  maskReveal(ctx, t, B3.final + 0.4, 'convertida en servicio.', 486 - 300, 1170, '64px Zilla', C.ochre, 0.4);
  const k3 = sm(t, B3.final + 0.8, B3.final + 1.1, back);
  if (k3 > 0) { const p = 1 + 0.04 * pulse(t); ctx.save(); ctx.globalAlpha = clamp(k3); ctx.translate(486, 1290); ctx.scale(k3 * p, k3 * p);
    fillRR(ctx, -190, -46, 380, 92, 46, C.ochre); txt(ctx, 'SÍGAME  →', 0, 3, '42px InterX', C.char, 'center', 'middle'); ctx.restore(); }
  ctx.globalAlpha = sm(t, B3.final + 1.0, B3.final + 1.4); txt(ctx, 'Néstor Santos', 486, 1420, '56px Caveat', 'rgba(242,234,219,0.9)', 'center'); ctx.globalAlpha = 1;
}

const SEQ = [[B3.open, bOpen], [B3.theme, bTheme], [B3.setup, bSetup], [B3.catalyst, bCatalyst], [B3.debate, bDebate], [B3.break2, bBreak2], [B3.bstory, bBStory],
  [B3.fun, bFun], [B3.mid, bMid], [B3.bad, bBad], [B3.dark, bDark], [B3.break3, bBreak3], [B3.finale, bFinale], [B3.final, bFinal]];
const HITS3 = [B3.catalyst, B3.break2, B3.fun, B3.mid, B3.finale];
function frame(ctx, t) {
  const im = (() => { let v = 0; for (const h of HITS3) { const d = t - h; if (d >= 0 && d < 0.4) v = Math.max(v, 1 - d / 0.4); } return v; })();
  ctx.save(); ctx.translate(Math.sin(t * 91) * 14 * im, Math.cos(t * 77) * 14 * im);
  if (im > 0) { ctx.translate(W / 2, H / 2); ctx.scale(1 + im * 0.03, 1 + im * 0.03); ctx.translate(-W / 2, -H / 2); }
  let f = SEQ[0][1]; for (const [s, fn] of SEQ) if (t >= s) f = fn; f(ctx, t);
  ctx.restore();
  for (const h of HITS3) { const d = t - h; if (d >= 0 && d < 0.1) { ctx.fillStyle = `rgba(242,234,219,${0.5 * (1 - d / 0.1)})`; ctx.fillRect(0, 0, W, H); } }
  for (const h of HITS3) { const k = prog(t, h - 0.13, h); if (k > 0 && k < 1) { ctx.save(); ctx.translate(lerp(-W * 0.4, W * 1.4, eio(k)), H / 2); ctx.rotate(0.2); ctx.fillStyle = C.ochre; ctx.fillRect(-90, -H, 180, H * 2); ctx.restore(); } }
  // cortes suaves (fundido rápido) en los cambios sin golpe
  for (const [s] of SEQ) { if (HITS3.includes(s) || s === 0) continue; const d = t - s; if (d >= 0 && d < 0.12) { ctx.fillStyle = `rgba(27,26,24,${0.6 * (1 - d / 0.12)})`; ctx.fillRect(0, 0, W, H); } }
  ctx.drawImage(A.vig, 0, 0);
  ctx.save(); ctx.globalCompositeOperation = 'overlay'; ctx.globalAlpha = 0.09; ctx.drawImage(A.grain[Math.floor(t * FPS) % 4], 0, 0, W, H); ctx.restore();
  const fo = Math.max(1 - prog(t, 0, 0.15), prog(t, DUR - 0.35, DUR)); if (fo > 0) { ctx.fillStyle = `rgba(27,26,24,${fo})`; ctx.fillRect(0, 0, W, H); }
}

async function main() {
  const args = process.argv.slice(2); const [cv, ctx] = mk(W, H); await assets();
  if (args[0] === '--still') { for (let i = 1; i < args.length; i += 2) { ctx.setTransform(1, 0, 0, 1, 0, 0); frame(ctx, parseFloat(args[i])); fs.writeFileSync(args[i + 1], cv.toBuffer('image/png')); } return; }
  const from = parseInt(args[args.indexOf('--from') + 1] || '0'), to = Math.min(NFR, parseInt(args[args.indexOf('--to') + 1] || String(NFR)));
  let fr = from; const out = process.stdout;
  const step = () => { while (fr < to) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; frame(ctx, fr / FPS); fr++;
    if (!out.write(Buffer.from(ctx.getImageData(0, 0, W, H).data.buffer))) { out.once('drain', step); return; } } out.end(); };
  step();
}
main();
