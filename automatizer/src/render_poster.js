// Archivo generado por build_v4.sh: cabecera de render_v2.js + src/poster_shots.js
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
  for (const n of ['23', '04', '14', '12', '28', '01']) A[n] = await loadImage(path.join(ROOT, 'build', 'photos', `${n}.jpg`));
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


// ================== Apertura: póster de cine «AUTOMATIZER» (4 s) ==================
GlobalFonts.registerFromPath(F('BebasNeue-Regular.ttf'), 'Bebas');
GlobalFonts.registerFromPath(F('Oswald.ttf'), 'Oswald');
const PDUR = 4.0;
function spaced(ctx, s, cx, y, font, fill, sp) { // texto con espaciado entre letras, centrado
  ctx.font = font; ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
  const ws = [...s].map((c) => ctx.measureText(c).width); const tw = ws.reduce((a, b) => a + b, 0) + sp * (s.length - 1);
  let x = cx - tw / 2; ctx.fillStyle = fill; [...s].forEach((c, i) => { ctx.fillText(c, x, y); x += ws[i] + sp; }); return tw;
}
function posterFrame(ctx, t) {
  ctx.fillStyle = '#0d0c0b'; ctx.fillRect(0, 0, W, H);
  // héroe: luz de recorte ocre y empuje lento
  const reveal = sm(t, 0.1, 1.0), push = t > 3.2 ? sm(t, 3.2, PDUR, (k) => k * k) : 0;
  ctx.save(); ctx.globalAlpha = reveal;
  const z = lerp(1.16, 1.08, prog(t, 0, 3.2)) + push * 0.5; ctx.translate(W / 2, 760); ctx.scale(z, z); ctx.translate(-W / 2, -760);
  photo(ctx, A['23'], 0, 0.94, 0.94, 0, 0, 30, 30);
  ctx.restore();
  // etalonaje de póster: contraste, viñeta fuerte, luz ocre desde arriba
  ctx.fillStyle = 'rgba(13,12,11,0.42)'; ctx.fillRect(0, 0, W, H);
  const tg = ctx.createLinearGradient(0, 0, 0, 560); tg.addColorStop(0, 'rgba(13,12,11,1)'); tg.addColorStop(0.3, 'rgba(13,12,11,0.92)'); tg.addColorStop(1, 'rgba(13,12,11,0)'); ctx.fillStyle = tg; ctx.fillRect(0, 0, W, 520);
  const top = ctx.createRadialGradient(W * 0.75, -100, 50, W * 0.6, 200, 1100); top.addColorStop(0, 'rgba(201,143,38,0.45)'); top.addColorStop(1, 'rgba(201,143,38,0)');
  ctx.save(); ctx.globalCompositeOperation = 'overlay'; ctx.fillStyle = top; ctx.fillRect(0, 0, W, H); ctx.restore();
  const g = ctx.createLinearGradient(0, H * 0.42, 0, H); g.addColorStop(0, 'rgba(13,12,11,0)'); g.addColorStop(0.32, 'rgba(13,12,11,0.88)'); g.addColorStop(1, 'rgba(13,12,11,1)');
  ctx.fillStyle = g; ctx.fillRect(0, H * 0.42, W, H * 0.58);
  // destello que barre la imagen al aparecer
  const fl = prog(t, 0.2, 1.2); if (fl > 0 && fl < 1) { const x = lerp(-300, W + 300, eio(fl)); const fg = ctx.createLinearGradient(x - 220, 0, x + 220, 0);
    fg.addColorStop(0, 'rgba(255,220,160,0)'); fg.addColorStop(0.5, `rgba(255,220,160,${0.35 * Math.sin(fl * Math.PI)})`); fg.addColorStop(1, 'rgba(255,220,160,0)');
    ctx.save(); ctx.globalCompositeOperation = 'screen'; ctx.fillStyle = fg; ctx.fillRect(0, 0, W, H); ctx.restore(); }
  // nombre arriba (como en los pósters: el protagonista sobre el título)
  const nk = sm(t, 0.4, 1.3, eo);
  ctx.save(); ctx.globalAlpha = nk; spaced(ctx, 'NÉSTOR SANTOS', 486, 300, '46px Oswald', C.ivory, lerp(40, 14, nk)); ctx.restore();
  // frase gancho
  const tk = sm(t, 1.7, 2.2);
  ctx.save(); ctx.globalAlpha = tk; spaced(ctx, 'NADIE COMPRA DEMOS.', 486, 372, '30px Oswald', C.ochre, 10); ctx.restore();
  // título
  const k = prog(t, 0.95, 1.3);
  if (t >= 0.95) {
    const sc = lerp(1.6, 1, eo5(k));
    // capa propia del título: el brillo afecta solo a las letras
    const [tc, tx] = mk(1080, 320); tx.translate(540, 250);
    tx.font = '176px Bebas'; const tw = tx.measureText('AUTOMATIZER').width + 6 * 10;
    const mg = tx.createLinearGradient(0, -170, 0, 10); mg.addColorStop(0, '#f4d28a'); mg.addColorStop(0.5, C.ochre); mg.addColorStop(1, '#7a520f');
    spaced(tx, 'AUTOMATIZER', 0, 0, '176px Bebas', mg, 6);
    const sh = prog(t, 1.35, 2.0); if (sh > 0 && sh < 1) { tx.globalCompositeOperation = 'source-atop';
      const sx = lerp(-tw / 2 - 150, tw / 2 + 150, sh); const sg = tx.createLinearGradient(sx - 90, 0, sx + 90, 0); sg.addColorStop(0, 'rgba(255,255,255,0)'); sg.addColorStop(0.5, 'rgba(255,250,235,0.85)'); sg.addColorStop(1, 'rgba(255,255,255,0)');
      tx.fillStyle = sg; tx.fillRect(-540, -250, 1080, 320); }
    ctx.save(); ctx.globalAlpha = clamp(k * 3); ctx.translate(486, 1200); ctx.scale(sc, sc);
    ctx.shadowColor = 'rgba(201,143,38,0.45)'; ctx.shadowBlur = 30 + 50 * (1 - k); ctx.drawImage(tc, -540, -250); noShadow(ctx);
    ctx.restore();
  }
  const sub = sm(t, 1.9, 2.4);
  ctx.save(); ctx.globalAlpha = sub; spaced(ctx, 'SU EXPERIENCIA. SU CRITERIO. SU NUEVA PROFESIÓN.', 486, 1270, '27px Oswald', C.ivory, 3); ctx.restore();
  // bloque de créditos (billing block)
  const bk = sm(t, 2.3, 2.8);
  ctx.save(); ctx.globalAlpha = bk * 0.75;
  spaced(ctx, 'UNA HISTORIA DE NÉSTOR SANTOS   BASADA EN TRABAJO TERMINADO   MÚSICA ORIGINAL WESTERN ELÉCTRICO', 486, 1345, '17px Oswald', C.ivory2, 1.5);
  spaced(ctx, 'CON LA PARTICIPACIÓN ESPECIAL DE LA INTELIGENCIA ARTIFICIAL   Y 40 CUENTAS POR COBRAR', 486, 1371, '17px Oswald', C.ivory2, 1.5);
  ctx.restore();
  const ek = sm(t, 2.7, 3.0, back);
  if (ek > 0) { ctx.save(); ctx.globalAlpha = clamp(ek); spaced(ctx, 'ESTRENO HOY', 486, 1440, '52px Bebas', C.ochre, 12); ctx.restore(); }
  // marco fino de póster
  ctx.strokeStyle = `rgba(201,143,38,${0.35 * sm(t, 0.6, 1.4)})`; ctx.lineWidth = 2; ctx.strokeRect(40, 40, W - 80, H - 80);
  ctx.drawImage(A.vig, 0, 0);
  ctx.save(); ctx.globalCompositeOperation = 'overlay'; ctx.globalAlpha = 0.12; ctx.drawImage(A.grain[Math.floor(t * FPS) % 4], 0, 0, W, H); ctx.restore();
  // entrada desde negro y salida al primer beat de la historia
  const fo = Math.max(1 - prog(t, 0, 0.25), prog(t, PDUR - 0.35, PDUR)); if (fo > 0) { ctx.fillStyle = `rgba(13,12,11,${fo})`; ctx.fillRect(0, 0, W, H); }
}
async function main() {
  const args = process.argv.slice(2); const [cv, ctx] = mk(W, H); await assets();
  if (args[0] === '--still') { for (let i = 1; i < args.length; i += 2) { ctx.setTransform(1, 0, 0, 1, 0, 0); posterFrame(ctx, parseFloat(args[i])); fs.writeFileSync(args[i + 1], cv.toBuffer('image/png')); } return; }
  const n = Math.round(PDUR * FPS); const out = process.stdout; let f = 0;
  const step = () => { while (f < n) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; posterFrame(ctx, f / FPS); f++;
    if (!out.write(Buffer.from(ctx.getImageData(0, 0, W, H).data.buffer))) { out.once('drain', step); return; } } out.end(); };
  step();
}
main();
