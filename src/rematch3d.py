"""Ezhuthachan vs Washington: THE REMATCH. Reuses the stage and characters from scene3d.py.
Rounds: tug of war (parrot pecks), coconut catch (tricorn hat), tea time (pulled chai vs Boston Tea Party) -> draw."""
import sys, os, math, random
OUTDIR = sys.argv[1]
FLIST = [int(x) for x in sys.argv[2].split(",")] if "," in sys.argv[2] else None
FA, FB = (0, 0) if FLIST else (int(sys.argv[2]), int(sys.argv[3]))
sys.argv = [sys.argv[0], OUTDIR, "0", "0", "540", "960", "10"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene3d as S
from scene3d import E, G, P, sphere, cyl, box, empty, mat, ease, seg, show
from mathutils import Vector
import bpy

ROPE = cyl((0, -0.55, 1.25), 0.05, 3.4, mat("rope", (0.75, 0.6, 0.35)), rot=(0, math.pi / 2, 0), verts=12)
COCOS = [sphere((0, 0, 8), 0.17, S.COCO) for _ in range(7)]
BOWL = sphere((0, 0, 0), (0.35, 0.35, 0.15), S.WOOD)
CUP_HI = cyl((0, 0, 0), 0.15, 0.3, mat("steelcup", (0.75, 0.75, 0.78), 0.15), verts=16)
CUP_LO = cyl((0, 0, 0), 0.15, 0.3, mat("steelcup", (0.75, 0.75, 0.78), 0.15), verts=16)
STREAM = cyl((0, 0, 0), 0.05, 1.0, mat("chai", (0.6, 0.38, 0.2), 0.2), verts=8)
CRATE = box((0, 0, 0), (0.6, 0.45, 0.45), S.WOOD)
SPLASH = [sphere((0, 0, 0), 0.07, S.WATER) for _ in range(10)]
EXTRA = [ROPE, BOWL, CUP_HI, CUP_LO, STREAM, CRATE] + COCOS + SPLASH

def hand_world(arm_piv, length=0.74):
    bpy.context.view_layer.update()
    return arm_piv.matrix_world @ Vector((0, 0, -length))

def pose2(t):
    S.pose(min(t, 3.4))                     # resets everything; intro reused for t < 3.5
    show(EXTRA, False)
    G["hat"].parent = G["wig"]; G["hat"].location = (0, 0, 0.36); G["hat"].rotation_euler = (0, 0, 0); G["hat"].scale = (1, 1, 1)
    G["body"].location = (0, 0, 0); E["head"].rotation_euler = (0, 0, 0); P["root"].rotation_euler = (0, 0, 0)
    if t < 3.5:
        return
    show(S.R3, False); G["hatchet"].hide_render = True; G["quill"].hide_render = True
    E["ola"].hide_render = True; E["narayam"].hide_render = True
    for ch in (E, G):
        ch["armL"].rotation_euler = (0, 0, 0); ch["armR"].rotation_euler = (0, 0, 0); ch["head"].rotation_euler = (0, 0, 0)
        S.look(ch, 0); S.mouth(ch, 0.1)
    S.cam.location = (0, -10.5, 2.4); S.cam.data.lens = 26; S.tgt.location = (0, 0, 1.7)
    E["root"].location = (-1.4, -0.2, 0.2); G["root"].location = (1.4, -0.2, 0.2)
    P["root"].location = (-0.95, -0.2, 2.2)

    if t < 14:   # ---------------- ROUND 1: tug of war, parrot pecks Washington's hand
        lt = t - 3.5
        sway = 0.25 * math.sin(lt * 2.2) if lt < 6 else 0
        yank = ease(seg(lt, 6.3, 7.2))
        shift = sway - 1.2 * yank
        E["root"].location = (-1.4 + shift * 0.4, -0.2, 0.2); G["root"].location = (1.4 + shift, -0.2, 0.2)
        E["body"].rotation_euler = (0, -0.3, 0)
        G["body"].rotation_euler = (0, 0.3 - 1.0 * yank, 0)
        E["armR"].rotation_euler = (-0.5, -1.35, 0); E["armL"].rotation_euler = (-0.5, -1.15, 0)
        G["armL"].rotation_euler = (-0.5, 1.35, 0); G["armR"].rotation_euler = (-0.5, 1.15, 0)
        ROPE.hide_render = False; ROPE.location = (shift * 0.7, -0.7, 1.25 + 0.05 * math.sin(lt * 9))
        S.mouth(E, 0.6); S.mouth(G, 0.6); S.look(E, 1); S.look(G, -1)
        # parrot flies over and pecks (4.5-6.3s)
        fly = ease(seg(lt, 4.3, 5.6))
        P["root"].location = Vector((-0.95, -0.2, 2.2)).lerp(Vector((1.05 + shift, -0.75, 1.55)), fly) + Vector((0, 0, 0.6 * math.sin(fly * math.pi)))
        for w, s in ((P["wingL"], -1), (P["wingR"], 1)): w.rotation_euler = (0, s * 0.9 * abs(math.sin(lt * 18)) if 0 < fly < 1 else 0, 0)
        if 5.6 < lt < 6.4: P["root"].rotation_euler = (0.5 * abs(math.sin(lt * 25)), 0, 0)
        if lt > 6.3:
            S.mouth(G, 1.0); S.look(G, 0, 1)
            G["armL"].rotation_euler = (0, 2.6, 0); G["armR"].rotation_euler = (0, -2.6, 0)   # lets go, flails
            ROPE.location = (-1.0 * yank, -0.7, 1.25 - 0.9 * yank)
            P["root"].location = Vector((1.05 + shift, -0.75, 1.55)).lerp(Vector((-0.95, -0.2, 2.2)), ease(seg(lt, 7.5, 8.6)))
            if lt > 8.6: E["armL"].rotation_euler = (-1.2, 0, 0.5); E["armR"].rotation_euler = (-1.2, 0, -0.5); E["body"].rotation_euler = (0, 0, 0)
        S.tgt.location = (0, 0, 1.4); S.cam.location = (0, -10.0, 2.8); S.cam.data.lens = 22

    elif t < 24.5:   # ---------------- ROUND 2: coconut catch, Washington uses his tricorn
        lt = t - 14
        S.tgt.location = (0, 0, 2.2); S.cam.location = (0, -11.0, 2.6); S.cam.data.lens = 24
        BOWL.hide_render = False
        E["armL"].rotation_euler = (-1.0, 0, 0.4); E["armR"].rotation_euler = (-1.0, 0, -0.4)
        hb = (hand_world(E["armL"]) + hand_world(E["armR"])) / 2
        BOWL.location = hb + Vector((0, -0.05, 0.05))
        # Washington takes the hat off and holds it upside down
        G["hat"].parent = None
        G["armL"].rotation_euler = (-1.0, 0, 0.4); G["armR"].rotation_euler = (-1.0, 0, -0.4)
        hg = (hand_world(G["armL"]) + hand_world(G["armR"])) / 2
        G["hat"].location = hg + Vector((0, -0.05, 0.12)); G["hat"].rotation_euler = (math.pi, 0, 0); G["hat"].scale = (1.3, 1.3, 1.3)
        drops = [(0.8, "E", True), (1.8, "G", True), (2.8, "E", False), (3.6, "G", True), (4.6, "G", True), (5.6, "E", False), (6.4, "G", True)]
        for k, (t0, who, caught) in enumerate(drops):
            c = COCOS[k]; tgt = hb if who == "E" else hg
            q = seg(lt, t0, t0 + 0.9)
            if q <= 0: continue
            c.hide_render = False
            if q < 1:
                c.location = Vector((tgt.x + (0.6 if who == "E" else -0.6) * (1 - q), tgt.y, 6.5 - (6.5 - tgt.z - 0.1) * q * q))
            elif caught:
                c.location = tgt + Vector((0.12 * (k % 3 - 1), 0, 0.15))
            else:   # missed: bounces off the floor and rolls away
                b = lt - t0 - 0.9
                c.location = Vector((tgt.x - 1.5 * b, -0.8, max(0.37, tgt.z - 3 * b + 2.5 * b * b if b < 1.2 else 0.37)))
                S.mouth(E, 0.8); E["head"].rotation_euler = (0.3, 0, 0)
        if lt > 7.6:
            S.mouth(G, 0.8); G["body"].location.z = abs(math.sin(lt * 8)) * 0.15

    elif t < 36:   # ---------------- ROUND 3: tea time, pulled chai vs Boston Tea Party
        lt = t - 24.5
        S.cam.location = (0, -10.5, 2.6); S.tgt.location = (0, 0, 1.8)
        # Ezhuthachan pulls chai: one cup high, one low, stream grows
        pull = 0.4 + 0.5 * ease(seg(lt, 0.5, 3.0)) + 0.08 * math.sin(lt * 6)
        E["armR"].rotation_euler = (-1.4 - 1.0 * min(1, pull), 0, -0.35); E["armL"].rotation_euler = (-0.9, 0, 0.35)
        hi = hand_world(E["armR"]); lo = hand_world(E["armL"])
        CUP_HI.hide_render = CUP_LO.hide_render = STREAM.hide_render = False
        CUP_HI.location = hi + Vector((0, -0.15, 0.0)); CUP_HI.rotation_euler = (0.3, 0, 0)
        CUP_LO.location = lo + Vector((0, -0.15, 0.1))
        mid = (CUP_HI.location + CUP_LO.location) / 2; d = CUP_HI.location - CUP_LO.location
        STREAM.location = mid; STREAM.scale = (1, 1, d.length)
        STREAM.rotation_euler = (-math.atan2(d.y, d.z), math.atan2(d.x, math.hypot(d.y, d.z)), 0)
        S.look(E, 0.6, 0.6)
        # Washington lifts a tea crate and hurls it off stage (Boston Tea Party)
        CRATE.hide_render = False
        lift = ease(seg(lt, 1.0, 2.5)); throw = seg(lt, 3.5, 5.0)
        G["armL"].rotation_euler = (0, 2.4 * lift, 0); G["armR"].rotation_euler = (0, -2.4 * lift, 0)
        if throw <= 0:
            CRATE.location = Vector((1.4, -0.3, 1.0 + 1.9 * lift))
        else:
            CRATE.location = Vector((1.4 + 4 * throw, -0.3, 2.9 + 2.0 * math.sin(throw * math.pi) - 2.5 * throw * throw))
            CRATE.rotation_euler = (throw * 5, throw * 3, 0)
            G["armL"].rotation_euler = (0, 0.4, 0); G["armR"].rotation_euler = (0, -0.4, 0); S.mouth(G, 0.9)
        if 5.0 < lt < 6.5:
            for k, s in enumerate(SPLASH):
                s.hide_render = False; q = lt - 5.0; a = k / 10 * 2 * math.pi
                s.location = (4.9 + 0.8 * q * math.cos(a), -0.3 + 0.3 * math.sin(a), 0.4 + 2.5 * q - 4 * q * q)
        # parrot judge: looks left, right, left... then spins its head: DRAW
        jt = lt - 6.5
        if jt > 0:
            P["root"].location = (0, -0.6, 3.0 + 0.1 * math.sin(lt * 6))
            for w, s in ((P["wingL"], -1), (P["wingR"], 1)): w.rotation_euler = (0, s * 0.9 * abs(math.sin(lt * 18)), 0)
            P["root"].rotation_euler = (0, 0, (math.sin(jt * 3) * 1.2) if jt < 2.5 else (jt - 2.5) * 12)
            S.look(E, 0.5, 1); S.look(G, -0.5, 1)

    else:          # ---------------- finale: draw, both shake hands, parrot on top
        lt = t - 36
        E["root"].location = (-0.75, -0.2, 0.2); G["root"].location = (0.75, -0.2, 0.2)
        E["armR"].rotation_euler = (-1.2, -0.5, 0); G["armL"].rotation_euler = (-1.2, 0.5, 0)
        shake = 0.15 * math.sin(lt * 10)
        E["armR"].rotation_euler = (-1.2 + shake, -0.5, 0); G["armL"].rotation_euler = (-1.2 + shake, 0.5, 0)
        S.mouth(E, 0.5); S.mouth(G, 0.5); S.look(E, 1); S.look(G, -1)
        P["root"].location = (0, -0.25, 2.9 + abs(math.sin(lt * 6)) * 0.12)
        S.cam.location = (0, -9.5, 2.4)

TOTAL = 40.0
if __name__ == "__main__":
    for f in (FLIST or range(FA, min(FB, int(TOTAL * S.FPS) - 1) + 1)):
        path = f"{OUTDIR}/f{f:04d}.png"
        if os.path.exists(path): continue
        pose2(f / S.FPS)
        S.sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("frame", f, flush=True)
