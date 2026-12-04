"""Montaje del spot de arriendo — Casa en Barichara (45 s, 4:5, Meta).

Uso:
    python3 build.py [--preview] [--work DIR] [--out FILE]

Lee config.json (tomas, puntos de entrada, textos), genera gráficos y música,
renderiza cada segmento con movimiento de cámara + congelado con placa de madera,
une con transiciones rápidas, aplica etalonaje cálido y mezcla la música.
"""
import argparse
import glob
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
W, H, FPS = 1080, 1350, 30
UP_W, UP_H = 1620, 2025          # sobre-escala para movimientos sin pérdida


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(" ".join(cmd))
        print(r.stderr[-3000:])
        raise SystemExit(1)
    return r.stdout


def probe_dur(path):
    return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))


def resolve(path):
    """Encuentra el clip aunque cambie la extensión o las mayúsculas."""
    p = os.path.join(ROOT, path)
    if os.path.exists(p):
        return p
    stem = os.path.splitext(os.path.basename(path))[0].lower().replace(" ", "")
    for f in glob.glob(os.path.join(ROOT, "clips", "*")):
        s = os.path.splitext(os.path.basename(f))[0].lower().replace(" ", "")
        if s == stem:
            return f
    raise SystemExit(f"No encuentro el clip {path}")


# ------------------------------------------------------------ movimientos
def ease_out(p):
    return f"(1-pow(1-({p}),3))"


def motion(move, live_f, hold_f):
    """Expresiones zoompan: movimiento rápido en la parte viva, deriva lenta en el congelado."""
    p = f"min(on/{max(live_f, 1)},1)"
    e = ease_out(p)
    q = f"max(0,min((on-{live_f})/{max(hold_f, 1)},1))"
    cx = "iw/2-(iw/zoom/2)"
    cy = "ih/2-(ih/zoom/2)"
    if move == "push":
        return f"1.0+0.14*{e}+0.03*{q}", cx, cy
    if move == "pull":
        return f"1.20-0.13*{e}-0.03*{q}", cx, cy
    if move == "tilt":
        z = f"1.18+0.02*{q}"
        return z, cx, f"(ih-ih/zoom)*(0.95-0.8*{e}-0.1*{q})"
    if move == "slow":
        return f"1.0+0.10*on/{live_f + hold_f}", cx, cy
    raise ValueError(move)


def overlay_chain(base, overlays, total):
    """overlays: lista de (png, t0, t1, anim). Devuelve (inputs, filtros, label final)."""
    inputs, filters = [], []
    cur = base
    for k, (png, t0, t1, anim) in enumerate(overlays):
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{total:.3f}", "-i", png]
        idx = k + 1
        fo = max(t0 + 0.3, t1 - 0.25)
        fin = f"fade=in:st={t0:.3f}:d=0.3:alpha=1," if t0 >= 0 else ""
        fout = f"fade=out:st={fo:.3f}:d=0.25:alpha=1" if t1 < total - 0.01 else "null"
        filters.append(f"[{idx}:v]format=rgba,{fin}{fout}[o{k}]")
        if t0 < 0:
            anim = "none"
        p = f"min(max((t-{t0:.3f})/0.45,0),1)"
        e = ease_out(p)
        if anim == "slideL":       # entra desde la izquierda
            x, y = f"-260*(1-{e})", "0"
        elif anim == "up":         # sube suave
            x, y = "0", f"50*(1-{e})"
        else:
            x, y = "0", "0"
        filters.append(f"[{cur}][o{k}]overlay=x='{x}':y='{y}':eval=frame:shortest=1[v{k}]")
        cur = f"v{k}"
    return inputs, filters, cur


def render_segment(out, src, t_in, live, speed, hold, move, overlays, tail, crop=None, blur=False):
    total = live + hold + tail
    live_f, hold_f = int(round(live * FPS)), int(round((hold + tail) * FPS))
    take = live * speed
    vf = [f"trim=start={t_in:.3f}:duration={take:.3f}", f"setpts=(PTS-STARTPTS)/{speed:.4f}",
          f"fps={FPS}"]
    if crop:   # recorte de la interfaz del celular: [x, y, w, h]
        vf.append("crop={2}:{3}:{0}:{1}".format(*crop))
    pan = move in ("panL", "panR")
    if pan:
        # traveling real: ventana 4:5 que recorre todo el ancho del cuadro
        p = f"min(t/{live:.3f},1)"
        e = ease_out(p)
        q = f"max(0,min((t-{live:.3f})/{max(hold + tail, 0.1):.3f},1))"
        a, b = (0.08, 0.80) if move == "panR" else (0.92, -0.80)
        dq = 0.07 if move == "panR" else -0.07
        vf += [f"scale=-2:{H}:flags=lanczos",
               f"tpad=stop_mode=clone:stop_duration={hold + tail + 1:.3f}",
               f"crop={W}:{H}:x='(iw-{W})*({a}+{b}*{e}+{dq}*{q})':y=0"]
    else:
        vf += [f"scale={UP_W}:{UP_H}:force_original_aspect_ratio=increase:flags=lanczos",
               f"crop={UP_W}:{UP_H}"]
    if not pan:
        # congela el último cuadro (y cubre fuentes que se queden cortas)
        vf.append(f"tpad=stop_mode=clone:stop_duration={hold + tail + 1:.3f}")
        z, x, y = motion(move, live_f, hold_f)
        vf.append(f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={FPS}")
    if blur:
        vf.append("gblur=sigma=18")
    vf += ["setsar=1", f"trim=duration={total:.3f}"]
    filters = [f"[0:v]{','.join(vf)}[base]"]
    inputs, ofil, last = overlay_chain("base", overlays, total)
    filters += ofil
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", src] + inputs + [
        "-filter_complex", ";".join(filters), "-map", f"[{last}]", "-an",
        "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv420p",
        "-r", str(FPS), out]
    sh(cmd)
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(HERE, "config.json"))
    ap.add_argument("--work", default=os.path.join(HERE, "build"))
    ap.add_argument("--out", default=os.path.join(ROOT, "renders", "barichara_arriendo_45s_4x5.mp4"))
    args = ap.parse_args()
    cfg = json.load(open(args.config))
    work = args.work
    gfx = os.path.join(work, "gfx")
    os.makedirs(gfx, exist_ok=True)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)

    print("· gráficos")
    sh(["python3", os.path.join(HERE, "gfx.py"), gfx, args.config])
    music = os.path.join(work, "music.wav")
    if not os.path.exists(music):
        print("· música")
        sh(["python3", os.path.join(HERE, "music.py"), music])

    src = {k: resolve(v) for k, v in cfg["sources"].items()}
    td = cfg["transition"]
    segs = []   # (archivo, duración nominal, transición de entrada)

    # 1) Intro aérea (Google 1): tramos con recortes distintos para esquivar la interfaz
    parts = cfg["intro"]
    a_src = src["aerial"]
    for j, it in enumerate(parts):
        last = j == len(parts) - 1
        dur = it["dur"]
        speed = (it["out"] - it["in"]) / (dur + td)
        f = os.path.join(work, f"s00_intro{j}.mp4")
        print(f"· intro aérea {j + 1}: x{speed:.2f}")
        ov = []
        t_off = sum(p["dur"] for p in parts[:j])
        for png, t0, t1, anim in [(f"{gfx}/intro_1.png", 0.3, 3.6, "up"),
                                  (f"{gfx}/intro_2.png", 0.6, 3.6, "up"),
                                  (f"{gfx}/intro_3.png", 1.0, 3.6, "up"),
                                  (f"{gfx}/pin.png", 3.9, 99, "slideL")]:
            a, b = t0 - t_off, min(t1 - t_off, dur + td)
            if b > 0.35 and a < dur + td:
                ov.append((png, max(a, 0.0) if a > 0 else -1.0, b, anim))
        render_segment(f, a_src, it["in"], dur + td, speed, 0, "slow", ov, 0, crop=it["crop"])
        segs.append((f, dur, None if j == 0 else "fade"))

    # 2) Fachada (Google 2)
    fa = cfg["facade"]
    f = os.path.join(work, "s01_fachada.mp4")
    print("· fachada")
    render_segment(f, src[fa["src"]], fa["in"], fa["dur"] + td, fa.get("speed", 1.0), 0, fa["move"],
                   [(f"{gfx}/price.png", 0.35, fa["dur"] + td, "slideL")], 0, crop=fa.get("crop"))
    segs.append((f, fa["dur"], "zoomin"))

    # 3) Detalles: movimiento rápido + congelado con placa
    trans = ["smoothleft", "slideup", "smoothleft", "wipeleft", "slideleft",
             "smoothup", "smoothleft", "slideleft", "smoothright", "smoothleft"]
    dd, live, spd = cfg["detail_dur"], cfg["detail_live"], cfg["detail_speed"]
    for i, d in enumerate(cfg["details"]):
        f = os.path.join(work, f"s{i + 2:02d}_detalle.mp4")
        print(f"· detalle {i + 1}: {d['title']}")
        sp = d.get("speed", spd)
        t_in = max(0.0, d["freeze"] - live * sp)   # el congelado cae en el cuadro elegido
        render_segment(f, src["house"], t_in, live, sp, dd - live, d["move"],
                       [(f"{gfx}/label_{i:02d}.png", live + 0.05, dd + td, "slideL")], td)
        segs.append((f, dd, trans[i % len(trans)]))

    # 4) Cierre sobre la fachada desenfocada
    cl = cfg["closing_dur"]
    f = os.path.join(work, "s99_cierre.mp4")
    print("· cierre")
    render_segment(f, src[fa["src"]], fa["in"], cl, 0.5, 0, "slow",
                   [(f"{gfx}/close_0.png", 0.0, cl + 1, "none"),
                    (f"{gfx}/close_1.png", 0.25, cl + 1, "up"),
                    (f"{gfx}/close_2.png", 0.7, cl + 1, "up"),
                    (f"{gfx}/close_3.png", 1.1, cl + 1, "up"),
                    (f"{gfx}/close_4.png", 1.5, cl + 1, "up")], 0, crop=fa.get("crop"), blur=True)
    segs.append((f, cl, "fade"))

    # 5) Unión con transiciones + etalonaje cálido + música
    print("· montaje final")
    inputs, filt = [], []
    for s, _, _ in segs:
        inputs += ["-i", s]
    cur, t = "0:v", 0.0
    for k in range(1, len(segs)):
        t += segs[k - 1][1]
        filt.append(f"[{cur}][{k}:v]xfade=transition={segs[k][2]}:duration={td}:offset={t:.3f}[x{k}]")
        cur = f"x{k}"
    total = sum(s[1] for s in segs)
    grade = ("eq=contrast=1.05:saturation=1.06:gamma=1.06,"
             "colorbalance=rs=0.03:bs=-0.04:rm=0.04:bm=-0.03:rh=0.02:bh=-0.03,"
             "curves=r='0/0.02 0.5/0.53 1/1':g='0/0.01 0.5/0.51 1/0.99':b='0/0 0.5/0.48 1/0.95',"
             "vignette=angle=PI/7,noise=alls=2:allf=t,"
             f"trim=duration={total:.3f},format=yuv420p")
    filt.append(f"[{cur}]{grade}[vout]")
    n = len(segs)
    filt.append(f"[{n}:a]atrim=duration={total:.3f},afade=t=out:st={total - 1.2:.3f}:d=1.2,"
                f"loudnorm=I=-14:TP=-1.5:LRA=9[aout]")
    cmd = ["ffmpeg", "-y", "-v", "error"] + inputs + ["-i", music,
           "-filter_complex", ";".join(filt), "-map", "[vout]", "-map", "[aout]",
           "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-movflags", "+faststart", args.out]
    sh(cmd)
    print(f"listo: {args.out} ({probe_dur(args.out):.2f} s)")


if __name__ == "__main__":
    main()
