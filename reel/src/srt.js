// Exporta subtítulos sincronizados (.srt) desde los mismos bloques que se queman en el video
const { execFileSync } = require('child_process');
const path = require('path');
const cards = JSON.parse(execFileSync('node', [path.join(__dirname, 'render.js'), '--subs'], { maxBuffer: 1 << 24 }).toString());
const ts = (t) => { const ms = Math.round(t * 1000); const h = Math.floor(ms / 3600000), m = Math.floor(ms / 60000) % 60, s = Math.floor(ms / 1000) % 60, r = ms % 1000;
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')},${String(r).padStart(3, '0')}`; };
let out = ''; cards.forEach((c, i) => { const end = i + 1 < cards.length ? Math.min(c.end, cards[i + 1].start) : c.end; out += `${i + 1}\n${ts(Math.max(0, c.start))} --> ${ts(end)}\n${c.lines.join('\n')}\n\n`; });
process.stdout.write(out);
