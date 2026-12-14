"""Shaded 2D cartoon characters drawn with cairo: expressive face, lip sync, outfits, poses."""
import cairocffi as cairo, math

def mix(c, k):
    return tuple(max(0, min(1, v * k)) for v in c)

def rgrad(cx, cy, r, c, k_in=1.12, k_out=0.82):
    g = cairo.RadialGradient(cx - r * 0.3, cy - r * 0.35, r * 0.1, cx, cy, r * 1.15)
    g.add_color_stop_rgb(0, *mix(c, k_in)); g.add_color_stop_rgb(1, *mix(c, k_out)); return g

def lgrad(x0, y0, x1, y1, c, k0=1.1, k1=0.8):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    g.add_color_stop_rgb(0, *mix(c, k0)); g.add_color_stop_rgb(1, *mix(c, k1)); return g

def ell(ctx, x, y, rx, ry):
    ctx.save(); ctx.translate(x, y); ctx.scale(rx, ry); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()

SKIN = {"light": (0.86, 0.66, 0.52), "med": (0.76, 0.55, 0.40), "dark": (0.60, 0.41, 0.29)}

def default(base=None, **kw):
    p = dict(skin=SKIN["med"], hair="short", hair_col=(0.08, 0.06, 0.05), mustache=False, beard=0.0,
             bindi=False, earrings=False, glasses=False, wrinkles=False, outfit="tshirt", cloth=(0.25, 0.45, 0.8),
             cloth2=(0.9, 0.75, 0.2), belly=0.0, legs=False, lower="lungi", lower_col=(0.3, 0.45, 0.35),
             # expression
             eye_open=1.0, pupil=(0.0, 0.0), brow=0.0, brow_angry=0.0, mouth_open=0.0, smile=0.3,
             sweat=0.0, blush=0.0, tears=0.0, eye_squint=0.0, teeth=True, sunglasses=False,
             # pose (degrees: 0 = arm hanging down, positive = raised outward)
             armL=(10, 10), armR=(10, 10), tilt=0.0, lean=0.0, squash=1.0, walk=None)
    if base: p.update(base)
    p.update(kw); return p

def draw_arm(ctx, p, side, sx, sy, s, sleeve):
    a1, a2 = p["armL"] if side < 0 else p["armR"]
    up, fo = 105 * s, 95 * s
    t1 = math.radians(a1) * side; t2 = t1 + math.radians(a2) * side
    ex = sx + math.sin(t1) * up * (1 if side > 0 else 1); ey = sy + math.cos(t1) * up
    hx = ex + math.sin(t2) * fo; hy = ey + math.cos(t2) * fo
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    sk = p["skin"]
    ctx.set_line_width(38 * s); ctx.set_source_rgb(*mix(sk, 0.85))
    ctx.move_to(sx, sy); ctx.line_to(ex, ey); ctx.line_to(hx, hy); ctx.stroke()
    ctx.set_line_width(30 * s); ctx.set_source_rgb(*sk)
    ctx.move_to(sx, sy); ctx.line_to(ex, ey); ctx.line_to(hx, hy); ctx.stroke()
    if sleeve:
        ctx.set_line_width(46 * s); ctx.set_source_rgb(*mix(p["cloth"], 0.92))
        mx, my = sx + (ex - sx) * 0.55, sy + (ey - sy) * 0.55
        ctx.move_to(sx, sy); ctx.line_to(mx, my); ctx.stroke()
    ctx.set_source(rgrad(hx, hy, 20 * s, sk)); ell(ctx, hx, hy, 20 * s, 22 * s); ctx.fill()
    return hx, hy

def draw_body(ctx, p, s):
    c = p["cloth"]; b = p["belly"]
    sh = 105 * s; wb = (85 + 70 * b) * s; top = 115 * s; bot = 430 * s
    # legs / lower garment
    if p["legs"]:
        wk = p["walk"] or 0.0
        for side in (-1, 1):
            ph = math.sin(wk + (0 if side < 0 else math.pi))
            lx = side * 38 * s + ph * 18 * s
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.set_line_width(34 * s); ctx.set_source_rgb(*mix(p["skin"], 0.9))
            ctx.move_to(side * 40 * s, bot - 20 * s); ctx.line_to(lx, bot + 230 * s); ctx.stroke()
            ctx.set_source_rgb(0.15, 0.12, 0.1); ell(ctx, lx + side * 8 * s, bot + 240 * s, 30 * s, 13 * s); ctx.fill()
        if p["lower"] == "lungi":
            ctx.move_to(-wb - 8 * s, bot - 40 * s); ctx.line_to(wb + 8 * s, bot - 40 * s)
            ctx.line_to(wb - 5 * s, bot + 170 * s); ctx.line_to(-wb + 5 * s, bot + 170 * s); ctx.close_path()
            ctx.set_source(lgrad(-wb, 0, wb, 0, p["lower_col"])); ctx.fill_preserve()
            ctx.save(); ctx.clip()
            ctx.set_source_rgba(1, 1, 1, 0.18); ctx.set_line_width(5 * s)
            for k in range(-6, 7):
                ctx.move_to(k * 30 * s, bot - 40 * s); ctx.line_to(k * 30 * s, bot + 170 * s)
                ctx.move_to(-wb, bot + k * 30 * s); ctx.line_to(wb, bot + k * 30 * s)
            ctx.stroke(); ctx.restore()
    if p["legs"] and p["lower"] == "dress":
        ctx.move_to(-wb, bot - 40 * s); ctx.line_to(wb, bot - 40 * s)
        ctx.line_to(wb + 30 * s, bot + 225 * s); ctx.line_to(-wb - 30 * s, bot + 225 * s); ctx.close_path()
        ctx.set_source(lgrad(-wb, 0, wb, 0, c)); ctx.fill_preserve()
        ctx.save(); ctx.clip(); ctx.set_source_rgba(*p["cloth2"], 0.55)
        for i in range(-5, 6):
            for j in range(7):
                ell(ctx, i * 40 * s + (j % 2) * 20 * s, bot - 20 * s + j * 40 * s, 7 * s, 7 * s); ctx.fill()
        ctx.restore()
    # torso
    ctx.move_to(-sh, top + 30 * s)
    ctx.curve_to(-sh, top, -40 * s, top - 5 * s, 0, top - 5 * s)
    ctx.curve_to(40 * s, top - 5 * s, sh, top, sh, top + 30 * s)
    ctx.curve_to(sh + 10 * s + b * 40 * s, top + 160 * s, wb + 10 * s, bot - 60 * s, wb, bot)
    ctx.line_to(-wb, bot)
    ctx.curve_to(-wb - 10 * s, bot - 60 * s, -sh - 10 * s - b * 40 * s, top + 160 * s, -sh, top + 30 * s)
    ctx.close_path()
    if p["outfit"] == "vest":
        ctx.set_source(lgrad(-sh, 0, sh, 0, (0.95, 0.95, 0.93), 1.02, 0.82)); ctx.fill_preserve()
        ctx.save(); ctx.clip()
        # skin neckline + arm holes
        ctx.set_source_rgb(*p["skin"]); ell(ctx, 0, top + 15 * s, 55 * s, 45 * s); ctx.fill()
        for side in (-1, 1):
            ctx.set_source_rgb(*mix(p["skin"], 0.95)); ell(ctx, side * sh, top + 70 * s, 42 * s, 75 * s); ctx.fill()
        ctx.restore()
    else:
        ctx.set_source(lgrad(-sh, 0, sh, 0, c)); ctx.fill()
        if p["outfit"] == "nightie":
            pass
        if p["outfit"] in ("tshirt", "shirt", "nightie", "saree", "mundu", "coat"):
            ctx.set_source_rgb(*mix(p["skin"], 0.9)); ell(ctx, 0, top + 2 * s, 38 * s, 22 * s); ctx.fill()
        if p["outfit"] == "shirt":
            ctx.set_source_rgba(1, 1, 1, 0.5); ctx.set_line_width(3 * s)
            ctx.move_to(0, top + 20 * s); ctx.line_to(0, bot); ctx.stroke()
            for k in range(4): ell(ctx, 6 * s, top + 60 * s + k * 70 * s, 5 * s, 5 * s); ctx.fill()
        if p["outfit"] == "coat":
            ctx.set_source_rgb(0.95, 0.95, 0.97)
            ctx.move_to(-sh, top + 30 * s); ctx.line_to(-15 * s, top + 20 * s); ctx.line_to(-35 * s, bot); ctx.line_to(-wb, bot); ctx.close_path(); ctx.fill()
            ctx.move_to(sh, top + 30 * s); ctx.line_to(15 * s, top + 20 * s); ctx.line_to(35 * s, bot); ctx.line_to(wb, bot); ctx.close_path(); ctx.fill()
        if p["outfit"] == "nightie":
            ctx.save()
            ctx.move_to(-sh, top + 30 * s); ctx.curve_to(-sh, top, sh, top, sh, top + 30 * s)
            ctx.line_to(wb, bot); ctx.line_to(-wb, bot); ctx.close_path(); ctx.clip()
            ctx.set_source_rgba(*p["cloth2"], 0.55)
            for i in range(-4, 5):
                for j in range(8):
                    ell(ctx, i * 40 * s + (j % 2) * 20 * s, top + 40 * s + j * 45 * s, 7 * s, 7 * s); ctx.fill()
            ctx.restore()
        if p["outfit"] in ("saree", "mundu"):   # diagonal pallu with border
            ctx.save()
            ctx.move_to(-sh, top + 30 * s); ctx.curve_to(-sh, top, -40 * s, top - 5 * s, 0, top - 5 * s)
            ctx.line_to(sh, top + 30 * s); ctx.line_to(wb, bot); ctx.line_to(-wb, bot); ctx.close_path(); ctx.clip()
            ctx.move_to(-sh - 20 * s, top + 10 * s); ctx.line_to(-sh + 70 * s, top - 10 * s)
            ctx.line_to(wb + 30 * s, bot - 120 * s); ctx.line_to(wb + 30 * s, bot - 20 * s); ctx.close_path()
            ctx.set_source(lgrad(-sh, top, wb, bot, mix(c, 1.08))); ctx.fill()
            ctx.set_source_rgb(*p["cloth2"]); ctx.set_line_width(16 * s)
            ctx.move_to(-sh + 70 * s, top - 10 * s); ctx.line_to(wb + 30 * s, bot - 120 * s); ctx.stroke()
            ctx.restore()

def draw_hair_back(ctx, p, s):
    h = p["hair"]; c = p["hair_col"]
    if h in ("bun", "grey_bun"):
        ctx.set_source(rgrad(0, -95 * s, 48 * s, c, 1.3, 0.8)); ell(ctx, 0, -100 * s, 48 * s, 40 * s); ctx.fill()
    if h == "long":
        ctx.set_source(lgrad(0, -80 * s, 0, 160 * s, c, 1.2, 0.8))
        ctx.move_to(-85 * s, -20 * s); ctx.curve_to(-100 * s, 80 * s, -90 * s, 150 * s, -60 * s, 170 * s)
        ctx.line_to(60 * s, 170 * s); ctx.curve_to(90 * s, 150 * s, 100 * s, 80 * s, 85 * s, -20 * s); ctx.close_path(); ctx.fill()

def draw_hair_front(ctx, p, s):
    h = p["hair"]; c = p["hair_col"]
    ctx.set_source(rgrad(0, -70 * s, 90 * s, c, 1.35, 0.75))
    if h == "short":
        ctx.move_to(-78 * s, 0)
        ctx.curve_to(-90 * s, -70 * s, -50 * s, -122 * s, 10 * s, -120 * s)
        ctx.curve_to(65 * s, -118 * s, 92 * s, -75 * s, 78 * s, 0)
        ctx.curve_to(72 * s, -45 * s, 55 * s, -60 * s, 40 * s, -62 * s)
        ctx.curve_to(10 * s, -58 * s, -20 * s, -75 * s, -30 * s, -92 * s)   # swept fringe
        ctx.curve_to(-40 * s, -70 * s, -65 * s, -55 * s, -78 * s, 0); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.12); ctx.set_line_width(4 * s)
        ctx.move_to(-20 * s, -108 * s); ctx.curve_to(10 * s, -112 * s, 40 * s, -100 * s, 55 * s, -80 * s); ctx.stroke()
    elif h == "dad":   # receding hairline, thick sides
        for side in (-1, 1):
            ctx.move_to(side * 80 * s, 10 * s)
            ctx.curve_to(side * 88 * s, -50 * s, side * 70 * s, -85 * s, side * 40 * s, -95 * s)
            ctx.curve_to(side * 50 * s, -70 * s, side * 66 * s, -40 * s, side * 70 * s, 5 * s); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(*c, 0.55)
        ctx.move_to(-40 * s, -95 * s); ctx.curve_to(-15 * s, -108 * s, 15 * s, -108 * s, 40 * s, -95 * s)
        ctx.curve_to(15 * s, -100 * s, -15 * s, -100 * s, -40 * s, -95 * s); ctx.fill()
    elif h in ("bun", "grey_bun", "long"):
        ctx.move_to(-80 * s, 10 * s)
        ctx.curve_to(-92 * s, -70 * s, -45 * s, -112 * s, 0, -110 * s)
        ctx.curve_to(45 * s, -112 * s, 92 * s, -70 * s, 80 * s, 10 * s)
        ctx.curve_to(72 * s, -40 * s, 40 * s, -72 * s, 3 * s, -78 * s)
        ctx.curve_to(-40 * s, -72 * s, -72 * s, -40 * s, -80 * s, 10 * s); ctx.fill()
        ctx.set_source_rgba(*mix(p["skin"], 0.9), 1); ctx.set_line_width(3 * s)   # center parting
        ctx.move_to(0, -108 * s); ctx.line_to(2 * s, -80 * s); ctx.stroke()
    elif h == "uncle":
        ctx.move_to(-80 * s, 0)
        ctx.curve_to(-90 * s, -85 * s, -20 * s, -118 * s, 30 * s, -110 * s)
        ctx.curve_to(80 * s, -102 * s, 92 * s, -60 * s, 80 * s, 0)
        ctx.curve_to(70 * s, -55 * s, 40 * s, -75 * s, -10 * s, -72 * s)
        ctx.curve_to(-50 * s, -72 * s, -75 * s, -45 * s, -80 * s, 0); ctx.fill()

def draw_eye(ctx, p, x, y, s, side):
    op = p["eye_open"]
    sq = p["eye_squint"]
    rx, ry = 21 * s * (1 + 0.25 * max(0, op - 1)), 14 * s * max(0.0, op) * (1 - 0.5 * sq)
    if op < 0.12:   # closed: curved lash line
        ctx.set_source_rgb(0.12, 0.08, 0.06); ctx.set_line_width(4 * s)
        ctx.move_to(x - rx, y); ctx.curve_to(x - rx * 0.4, y + 8 * s, x + rx * 0.4, y + 8 * s, x + rx, y); ctx.stroke(); return
    ctx.save(); ell(ctx, x, y, rx, ry); ctx.clip()
    ctx.set_source_rgb(0.98, 0.97, 0.95); ctx.paint()
    px, py = p["pupil"]; ir = 11 * s * (1 if op <= 1.2 else 0.8)
    ix, iy = x + px * 9 * s, y + py * 6 * s
    ctx.set_source(rgrad(ix, iy, ir, (0.28, 0.17, 0.10), 1.4, 0.6)); ell(ctx, ix, iy, ir, ir); ctx.fill()
    ctx.set_source_rgb(0.03, 0.02, 0.02); ell(ctx, ix, iy, ir * 0.5, ir * 0.5); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.9); ell(ctx, ix - ir * 0.35, iy - ir * 0.4, ir * 0.25, ir * 0.25); ctx.fill()
    ctx.set_source_rgba(0.4, 0.25, 0.2, 0.25); ctx.rectangle(x - rx, y - ry, 2 * rx, ry * 0.5); ctx.fill()   # lid shadow
    ctx.restore()
    ctx.set_source_rgb(0.1, 0.07, 0.05); ctx.set_line_width(3.5 * s)   # upper lid line
    ctx.save(); ell(ctx, x, y, rx, ry); ctx.restore()
    ctx.new_path(); ctx.save(); ctx.translate(x, y); ctx.scale(rx, ry); ctx.arc(0, 0, 1, math.pi * 1.08, math.pi * 1.92); ctx.restore(); ctx.stroke()

def draw_face(ctx, p, s, t):
    sk = p["skin"]
    for side in (-1, 1):   # ears
        ctx.set_source(rgrad(side * 76 * s, 8 * s, 18 * s, mix(sk, 0.95))); ell(ctx, side * 76 * s, 8 * s, 15 * s, 25 * s); ctx.fill()
    # head shape (rounder top, softer jaw)
    ctx.move_to(-76 * s, 0)
    ctx.curve_to(-78 * s, -70 * s, -40 * s, -108 * s, 0, -108 * s)
    ctx.curve_to(40 * s, -108 * s, 78 * s, -70 * s, 76 * s, 0)
    ctx.curve_to(74 * s, 60 * s, 40 * s, 100 * s, 0, 102 * s)
    ctx.curve_to(-40 * s, 100 * s, -74 * s, 60 * s, -76 * s, 0); ctx.close_path()
    ctx.set_source(rgrad(0, -5 * s, 95 * s, sk, 1.1, 0.78)); ctx.fill()
    if p["beard"] > 0:
        ctx.set_source_rgba(*p["hair_col"], min(1, p["beard"]))
        ctx.move_to(-74 * s, 10 * s); ctx.curve_to(-72 * s, 70 * s + 120 * s * p["beard"], 72 * s, 70 * s + 120 * s * p["beard"], 74 * s, 10 * s)
        ctx.curve_to(50 * s, 60 * s, -50 * s, 60 * s, -74 * s, 10 * s); ctx.fill()
    if p["blush"] > 0:
        for side in (-1, 1):
            ctx.set_source_rgba(0.9, 0.3, 0.3, 0.35 * p["blush"]); ell(ctx, side * 45 * s, 35 * s, 18 * s, 10 * s); ctx.fill()
    # cheek shading + nose
    ctx.set_source_rgba(0.35, 0.18, 0.1, 0.18); ctx.set_line_width(5 * s); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(-3 * s, 2 * s); ctx.curve_to(-9 * s, 22 * s, -14 * s, 30 * s, -4 * s, 36 * s); ctx.stroke()
    ctx.set_source_rgba(0.3, 0.15, 0.08, 0.45)
    ell(ctx, -8 * s, 34 * s, 4 * s, 2.5 * s); ctx.fill(); ell(ctx, 8 * s, 34 * s, 4 * s, 2.5 * s); ctx.fill()
    if p["wrinkles"]:
        ctx.set_source_rgba(0.3, 0.15, 0.1, 0.3); ctx.set_line_width(2.5 * s)
        for side in (-1, 1):
            ctx.move_to(side * 20 * s, 38 * s); ctx.curve_to(side * 30 * s, 50 * s, side * 32 * s, 62 * s, side * 26 * s, 70 * s); ctx.stroke()
            ctx.move_to(side * 52 * s, -4 * s); ctx.line_to(side * 62 * s, -10 * s); ctx.stroke()
        ctx.move_to(-25 * s, -55 * s); ctx.line_to(25 * s, -55 * s); ctx.stroke()
    # eyes + brows
    for side in (-1, 1):
        draw_eye(ctx, p, side * 33 * s, -8 * s, s, side)
        by = -36 * s - p["brow"] * 12 * s
        inner = p["brow_angry"] * 10 * s
        ctx.set_source_rgb(*mix(p["hair_col"], 1.0)); ctx.set_line_width(8 * s)
        ctx.move_to(side * 14 * s, by + inner); ctx.curve_to(side * 30 * s, by - 6 * s, side * 44 * s, by - 6 * s, side * 54 * s, by + 4 * s - inner * 0.3); ctx.stroke()
    if p["glasses"]:
        ctx.set_source_rgba(0.35, 0.25, 0.15, 1); ctx.set_line_width(4 * s)
        for side in (-1, 1): ell(ctx, side * 33 * s, -8 * s, 28 * s, 22 * s); ctx.stroke()
        ctx.move_to(-6 * s, -10 * s); ctx.line_to(6 * s, -10 * s); ctx.stroke()
    if p["sunglasses"]:
        ctx.set_source_rgb(0.05, 0.05, 0.06)
        for side in (-1, 1):
            ctx.move_to(side * 8 * s, -22 * s); ctx.line_to(side * 62 * s, -24 * s); ctx.line_to(side * 56 * s, 4 * s); ctx.line_to(side * 14 * s, 6 * s); ctx.close_path(); ctx.fill()
        ctx.set_line_width(5 * s); ctx.move_to(-62 * s, -22 * s); ctx.line_to(62 * s, -22 * s); ctx.stroke()
        ctx.set_source_rgba(1, 1, 1, 0.35); ctx.move_to(-50 * s, -18 * s); ctx.line_to(-35 * s, -18 * s); ctx.line_to(-45 * s, -2 * s); ctx.close_path(); ctx.fill()
    if p["bindi"]:
        ctx.set_source_rgb(0.8, 0.05, 0.1); ell(ctx, 0, -42 * s, 6 * s, 6 * s); ctx.fill()
    # mouth
    mo = p["mouth_open"]; sm = p["smile"]; my = 58 * s; mw = 26 * s
    if mo > 0.05:
        ctx.move_to(-mw, my); ctx.curve_to(-mw * 0.5, my - 6 * s * sm, mw * 0.5, my - 6 * s * sm, mw, my)
        ctx.curve_to(mw * 0.7, my + 34 * s * mo, -mw * 0.7, my + 34 * s * mo, -mw, my); ctx.close_path()
        ctx.set_source_rgb(0.32, 0.06, 0.06); ctx.fill_preserve()
        ctx.save(); ctx.clip()
        if p["teeth"]: ctx.set_source_rgb(0.98, 0.96, 0.9); ctx.rectangle(-mw, my - 10 * s, 2 * mw, 10 * s); ctx.fill()
        ctx.set_source_rgb(0.85, 0.35, 0.35); ell(ctx, 0, my + 30 * s * mo, mw * 0.6, 10 * s); ctx.fill()
        ctx.restore()
    else:
        ctx.set_source_rgb(0.45, 0.15, 0.12); ctx.set_line_width(5 * s)
        ctx.move_to(-mw, my - 3 * s * sm); ctx.curve_to(-mw * 0.4, my + 12 * s * sm, mw * 0.4, my + 12 * s * sm, mw, my - 3 * s * sm); ctx.stroke()
    if p["mustache"]:
        ctx.set_source(rgrad(0, 44 * s, 40 * s, p["hair_col"], 1.6, 0.8))
        ctx.move_to(-40 * s, 54 * s); ctx.curve_to(-30 * s, 36 * s, -8 * s, 38 * s, 0, 44 * s)
        ctx.curve_to(8 * s, 38 * s, 30 * s, 36 * s, 40 * s, 54 * s)
        ctx.curve_to(25 * s, 50 * s, 10 * s, 52 * s, 0, 51 * s); ctx.curve_to(-10 * s, 52 * s, -25 * s, 50 * s, -40 * s, 54 * s); ctx.fill()
    if p["earrings"]:
        for side in (-1, 1):
            ctx.set_source_rgb(0.95, 0.75, 0.2); ell(ctx, side * 78 * s, 36 * s, 6 * s, 6 * s); ctx.fill()
    # sweat and tears
    if p["sweat"] > 0:
        n = int(1 + p["sweat"] * 4)
        for k in range(n):
            ph = (t * (1.2 + 0.4 * k) + k * 0.37) % 1.0
            sx = (-1) ** k * (60 + 6 * k) * s; sy = (-60 + ph * 150) * s
            ctx.set_source_rgba(0.55, 0.8, 1, 0.85)
            ctx.move_to(sx, sy - 14 * s); ctx.curve_to(sx + 10 * s, sy, sx + 8 * s, sy + 10 * s, sx, sy + 10 * s)
            ctx.curve_to(sx - 8 * s, sy + 10 * s, sx - 10 * s, sy, sx, sy - 14 * s); ctx.fill()
    if p["tears"] > 0:
        for side in (-1, 1):
            ctx.set_source_rgba(0.5, 0.75, 1, 0.8)
            w = 10 * s * p["tears"]
            ctx.rectangle(side * 33 * s - w / 2, 2 * s, w, 300 * s * p["tears"]); ctx.fill()

def person(ctx, p, x, y, s, t=0.0):
    """Draw a character with head centre at (x, y). s = scale (1.0 = head ~210 px tall)."""
    ctx.save(); ctx.translate(x, y)
    ctx.rotate(math.radians(p["lean"])); ctx.scale(1 / p["squash"] ** 0.5, p["squash"])
    # soft ground shadow
    if p["legs"]:
        ctx.set_source_rgba(0, 0, 0, 0.25); ell(ctx, 0, 690 * s, 150 * s, 22 * s); ctx.fill()
    draw_hair_back(ctx, p, s)
    sleeve = p["outfit"] in ("tshirt", "shirt", "coat", "nightie", "saree")
    # arms behind body when hanging
    draw_body(ctx, p, s)
    ctx.set_source_rgb(*mix(p["skin"], 0.85)); ctx.rectangle(-26 * s, 70 * s, 52 * s, 55 * s); ctx.fill()   # neck
    hands = {}
    for side in (-1, 1):
        hands[side] = draw_arm(ctx, p, side, side * 92 * s, 150 * s, s, sleeve)
    ctx.save(); ctx.rotate(math.radians(p["tilt"]))
    draw_face(ctx, p, s, t)
    draw_hair_front(ctx, p, s)
    ctx.restore()
    ctx.restore()
    # world-space hand positions for props
    m = cairo.Matrix(); m.translate(x, y); m.rotate(math.radians(p["lean"])); m.scale(1 / p["squash"] ** 0.5, p["squash"])
    return {k: m.transform_point(*v) for k, v in hands.items()}
