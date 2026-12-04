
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
