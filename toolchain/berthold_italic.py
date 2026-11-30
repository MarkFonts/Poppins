"""Prototype of the Berthold rules B1-B6 (a skeletal italic), on set.json glyphs.

B1  nodes of straight strokes (stems, spurs, diagonals) take the plain shear. Nodes of round runs take, about the glyph's
    centre: a smaller shear (SHEAR_SHARE of the angle), a rigid turn forward (TURN_SHARE of the angle), and a little
    height (TALLER); the centre lands where the plain slant puts it. Fitted on Berthold BQ Medium o s C G c e a: shear
    3.8-5.1 of 10.7 deg, turn 2.8-3.7 deg, height x1.03-1.06; H is a plain 10.67 deg shear.
B2  a straight stroke is found as a stroke, not as an edge: a line whose facing edge straight across the ink is a
    parallel line is a stroke edge, and both edges are pinned to the plain shear together, however the drawing splits
    them into pieces. A line whose two nodes are smooth is a flat inside a round, never a stroke edge. So a stroke's two edges always take the same move and can't turn into a wedge. The round's own
    on-curve node next to a straight stroke takes half, so the curve eases into it.
B3  every smooth on-curve node of a round moves along its own normal so the stroke there is as thick as in the roman,
    measured on the same node's normal; handles go with their node. Both sides move, so the centreline stays. A round's
    corner between moved nodes moves by the average of its neighbours, so the outline moves as a whole.
B4  every line that is level in the roman (terminal cuts, bars) follows its round and is re-levelled about its midpoint;
    level lines never pin a node to the plain shear.
B5  a letter whose nodes are mostly round grows ROUND_GROW in height about its middle.
B6  a capital that is round and nothing else (C G O Q) narrows by CONDENSE about its centre, advance too.
Same nodes, same order, same types: every output is the roman's points moved."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/Mark/Developer/Github/wordmarktools/stemperature/core/parts")
from wmparts import rungs as _rungs
from wmparts.parts import Parts

JOIN = "runon"       # how a round meets a straight: "runon" (option B: the whole round turns, continued past the stem
                     # and cut on the sheared straight) or "graded" (option A: the exterior takes EXT_SHARE of the turn)
EXT_SHARE = 0.55     # Berthold BQ: exterior bowls turn back ~2 deg where their counters turn ~3.5 deg
QUARTER = 0.0        # no ramp: a round part turns whole; the join is its shared node and handles (checked by J1)


def serifs_off():
    """For a sans with no serifs, flags, beaks, brackets, or balls (Poppins): the serif reader would read a hairline
    stem's flat end as a beak (Thin: a 19 u end, under its 25 u tip limit, above the bowl's overshoot) and hold it."""
    def none(self):
        self.serif_segs = set(); self.serifs = []
    _rungs.Outline._serifs = none


def part_weights(contours, stem):
    """Per node: 0 on straight parts (sheared), 1 on round parts (turned), and a ramp 0 -> 1 over a round side's
    last QUARTER of arc length before a node it shares with a straight part. Parts from wmparts' reader."""
    P = Parts(contours, slant=0.0, stem=stem); ol = P.ol
    offs = []; t = 0
    for c in contours: offs.append(t); t += len(c["nodes"])
    loc = lambda gi: max((ci, gi - o) for ci, o in enumerate(offs) if gi >= o)
    straight_walls = set(); round_walls = set()
    def flat(wi):         # a straight piece inside a round: the outline runs straight through both its ends
        segs_ = [ol.segs[k] for k in ol.walls[wi]]
        if not all(sg.kind == "line" for sg in segs_): return False
        a, b = loc(segs_[0].gi), loc(segs_[-1].gj)
        return continues(contours[a[0]], a[1]) and continues(contours[b[0]], b[1])
    def level(wi):        # a wall of level lines (a bar's edge, a terminal cut)
        return all(ol.segs[k].kind == "line" and abs(ol.segs[k].pts[0][1] - ol.segs[k].pts[-1][1]) < 0.5 for k in ol.walls[wi])
    for st in P.strokes:
        walls = list(st["walls"]); curved = any(ol.segs[k].kind == "curve" for w in walls for k in ol.walls[w])
        # a level bar (the e's) follows the round it joins and is re-levelled (B4); a bar between stems is held by the
        # stems' corner nodes
        if not curved and all(level(w) for w in walls): curved = True
        if not curved and any(flat(w) for w in walls): curved = True        # a flat inside a round is never a stem
        (round_walls if curved else straight_walls).update(walls)
    for wi, w in enumerate(ol.walls):                     # sides no stroke claimed: by their own shape
        if wi in straight_walls or wi in round_walls or P.kind.get(wi) in ("cut", "notch"): continue
        (round_walls if any(ol.segs[k].kind == "curve" for k in w) or level(wi) or flat(wi) else straight_walls).add(wi)
    w = [[None] * len(c["nodes"]) for c in contours]
    straight_nodes = set()
    for wi in straight_walls:
        for k in ol.walls[wi]:
            straight_nodes |= {loc(ol.segs[k].gi), loc(ol.segs[k].gj)}
    for ci, i in straight_nodes: w[ci][i] = 0.0
    for wi in round_walls:
        ks = ol.walls[wi]; L = sum(ol.segs[k].length for k in ks) or 1.0
        pos = [0.0]
        for k in ks: pos.append(pos[-1] + ol.segs[k].length)
        nodes = [loc(ol.segs[ks[0]].gi)] + [loc(ol.segs[k].gj) for k in ks]
        start_join, end_join = nodes[0] in straight_nodes, nodes[-1] in straight_nodes
        # a smooth join continues the stroke (the g's tail out of its stem): the part eases from the straight's map at
        # the join to its own over its whole length, so the stroke stays continuous; a corner join is cut (run-on)
        smooth_at = lambda nd: continues(contours[nd[0]], nd[1])
        ease_start = start_join and smooth_at(nodes[0]); ease_end = end_join and smooth_at(nodes[-1])
        exterior = any(ol.segs[k].pi == ol.segs[ks[0]].pi for w2 in straight_walls for k in ol.walls[w2])
        share = EXT_SHARE if (JOIN == "graded" and exterior) else 1.0
        for (ci, i), s in zip(nodes, pos):
            if (ci, i) in straight_nodes: continue
            ramp = 1.0
            if ease_start: ramp = min(ramp, s / L)
            if ease_end: ramp = min(ramp, (L - s) / L)
            if QUARTER > 0 and start_join and not ease_start: ramp = min(ramp, s / (QUARTER * L))
            if QUARTER > 0 and end_join and not ease_end: ramp = min(ramp, (L - s) / (QUARTER * L))
            w[ci][i] = max(w[ci][i] or 0.0, min(1.0, ramp) * share)
    # a cut joins the two edges of one stroke: both its ends take one weight. A cut that isn't level takes the shear
    # and nothing more (memory/RULES: terminal cuts never rotate); a level cut takes its ends' mean and is re-levelled
    for wi, w_ in enumerate(ol.walls):
        if P.kind.get(wi) != "cut": continue
        ends = [loc(ol.segs[w_[0]].gi), loc(ol.segs[w_[-1]].gj)]
        if not level(wi):
            for ci, i in ends: w[ci][i] = 0.0
            continue
        vals = [w[ci][i] for ci, i in ends if w[ci][i] is not None]
        if len(vals) == 2:
            for ci, i in ends: w[ci][i] = sum(vals) / 2
    for ci, c in enumerate(contours):                      # cuts' nodes and anything left: like their neighbours
        N = c["nodes"]; n = len(N); on = [j for j, q in enumerate(N) if q[2] != "o"]
        for j in on:
            if w[ci][j] is None:
                nb = [w[ci][on[(on.index(j) + d) % len(on)]] for d in (-1, 1)]
                nb = [x for x in nb if x is not None]; w[ci][j] = min(nb) if nb else 1.0
        for j in range(n):
            if N[j][2] == "o":
                owner = min(on, key=lambda o: min((j - o) % n, (o - j) % n)); w[ci][j] = w[ci][owner]
    return w

SHEAR_SHARE = 0.42   # Berthold: rounds shear 4.1-5.0 deg of 10.7
TURN_SHARE = 0.29    # Berthold: rounds turn forward 3.0-3.3 deg of 10.7
TALLER = 1.035       # Berthold: rounds x1.03-1.04 in height (o C G)
ROUND_GROW = 0.0     # B5 is in TALLER now
CONDENSE = 0.025     # Berthold: C and G advances -2.7 %
PARALLEL = 3.0       # degrees: two facing lines within this are the two edges of one straight stroke
REACH = 3.0          # x the stem: how far across the ink to look for the facing edge
CAPS_ROUND = {"C", "G", "O", "Q"}


def segments(c):
    """(on-curve index of the segment's end, [offcurve indices], start index) in contour order"""
    N = c["nodes"]; n = len(N); on = [i for i, q in enumerate(N) if q[2] != "o"]; out = []
    for a, b in zip(on, on[1:] + on[:1]):
        offs = []; i = (a + 1) % n
        while i != b: offs.append(i); i = (i + 1) % n
        out.append((b, offs, a))
    return out


def flatten(cs, steps=24):
    polys = []
    for c in cs:
        N = c["nodes"]; pts = []
        for b, offs, a in segments(c):
            P = [np.array(N[a][:2], float)] + [np.array(N[i][:2], float) for i in offs] + [np.array(N[b][:2], float)]
            if len(P) == 4:
                for t in np.linspace(0, 1, steps)[1:]:
                    pts.append(((1 - t) ** 3) * P[0] + 3 * ((1 - t) ** 2) * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3])
            else:
                pts.append(P[-1])
        polys.append(np.array(pts))
    return polys


def winding(polys, p):
    w = 0
    for P in polys:
        Q = np.roll(P, -1, axis=0)
        for a, b in zip(P, Q):
            if a[1] <= p[1] < b[1] or b[1] <= p[1] < a[1]:
                x = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                if x > p[0]: w += 1 if b[1] > a[1] else -1
    return w


def ray(polys, p0, d):
    best = None
    for P in polys:
        Q = np.roll(P, -1, axis=0)
        for a, b in zip(P, Q):
            e = b - a; den = d[0] * e[1] - d[1] * e[0]
            if abs(den) < 1e-12: continue
            w = a - p0; t = (w[0] * e[1] - w[1] * e[0]) / den; u = (w[0] * d[1] - w[1] * d[0]) / den
            if 0 <= u < 1 and t > 1.0 and (best is None or t < best): best = t
    return best


def straight_strokes(contours, stem):
    """{(contour, node)} on straight strokes: each line that isn't level looks straight across the ink from its middle;
    if the first edge it meets there is a parallel line, both lines are the two edges of one stroke."""
    segs = []        # (contour, start, end, is_line, polyline)
    for ci, c in enumerate(contours):
        N = c["nodes"]
        for b, offs, a in segments(c):
            P = [np.array(N[a][:2], float)] + [np.array(N[i][:2], float) for i in offs] + [np.array(N[b][:2], float)]
            if len(P) == 4:
                ts = np.linspace(0, 1, 24)
                pl = [((1 - t) ** 3) * P[0] + 3 * ((1 - t) ** 2) * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3] for t in ts]
            else:
                pl = [P[0], P[-1]]
            segs.append((ci, a, b, len(P) == 2, np.array(pl)))
    polys = flatten(contours)
    def first_hit(p0, d):
        best = None
        for k, (ci, a, b, is_line, pl) in enumerate(segs):
            for u0, u1 in zip(pl[:-1], pl[1:]):
                e = u1 - u0; den = d[0] * e[1] - d[1] * e[0]
                if abs(den) < 1e-12: continue
                w = u0 - p0; t = (w[0] * e[1] - w[1] * e[0]) / den; u = (w[0] * d[1] - w[1] * d[0]) / den
                if 0 <= u <= 1 and t > 1.0 and (best is None or t < best[0]): best = (t, k)
        return best
    pinned = set()
    for k, (ci, a, b, is_line, pl) in enumerate(segs):
        N0 = contours[ci]["nodes"]
        if not is_line or (N0[a][3] and N0[b][3]): continue           # a flat inside a round is not a stroke edge
        d = pl[1] - pl[0]; L = float(np.hypot(*d))
        if L < 1e-6 or abs(d[1]) < 0.5: continue                 # level lines follow their round (B4)
        u = d / L; n = np.array([-u[1], u[0]]); mid = (pl[0] + pl[1]) / 2
        if winding(polys, mid + 2 * n) == 0: n = -n                # look into the ink
        hit = first_hit(mid, n)
        if hit is None or hit[0] > REACH * stem: continue
        ci2, a2, b2, line2, pl2 = segs[hit[1]]
        N2 = contours[ci2]["nodes"]
        if not line2 or (N2[a2][3] and N2[b2][3]): continue
        d2 = pl2[1] - pl2[0]
        cross = abs(u[0] * d2[1] - u[1] * d2[0]) / max(float(np.hypot(*d2)), 1e-9)
        if cross <= math.sin(math.radians(PARALLEL)):
            pinned |= {(ci, a), (ci, b), (ci2, a2), (ci2, b2)}
    return pinned


def _bez(P, t):
    return ((1 - t) ** 3) * P[0] + 3 * ((1 - t) ** 2) * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3]


def _sub(P, t):
    """control points of the cubic P over [0, t]; t > 1 extends the curve past its end (the run-on)"""
    a = P[0] + t * (P[1] - P[0]); b = P[1] + t * (P[2] - P[1]); c = P[2] + t * (P[3] - P[2])
    d = a + t * (b - a); e = b + t * (c - b); f = d + t * (e - d)
    return [P[0], a, d, f]


def join_by_run_on(P, line_a, line_b):
    """The turned curve P (its join at P[3]), continued past its end, meets the sheared straight's line a-b at t*:
    -> the curve over [0, t*], so the join lands on the straight. None if they don't meet near the old join."""
    u = (line_b - line_a) / max(np.hypot(*(line_b - line_a)), 1e-9); n = np.array([-u[1], u[0]])
    f = lambda t: float(n @ (_bez(P, t) - line_a))
    ts = np.linspace(0.5, 1.6, 111); vals = [f(t) for t in ts]
    best = None
    for t0, t1, v0, v1 in zip(ts[:-1], ts[1:], vals[:-1], vals[1:]):
        if v0 == 0 or v0 * v1 < 0:
            lo, hi = t0, t1
            for _ in range(40):
                mid = (lo + hi) / 2
                if f(lo) * f(mid) <= 0: hi = mid
                else: lo = mid
            t = (lo + hi) / 2
            if best is None or abs(t - 1) < abs(best - 1): best = t
    return None if best is None else _sub(P, best)


def continues(contour, i):
    """True where the outline runs straight through on-curve node i: the line or handle arriving and the one leaving
    point the same way within 3 deg (tangent continuity, read from the geometry, not from the smooth flag, which the
    masters don't set alike)"""
    N = contour["nodes"]; n = len(N); p = np.array(N[i][:2], float)
    def leg(step):
        for k in range(1, n):
            q = np.array(N[(i + step * k) % n][:2], float)
            if np.hypot(*(q - p)) > 1e-6: return (q - p) / np.hypot(*(q - p))
        return None
    a, b = leg(-1), leg(+1)
    return a is not None and b is not None and float(a @ b) < -math.cos(math.radians(3.0))


def tangent(c, i):
    N = c["nodes"]; n = len(N); p = np.array(N[i][:2], float)
    for step in (1, 2, 3):
        a = np.array(N[(i - step) % n][:2], float); b = np.array(N[(i + step) % n][:2], float)
        t = b - a
        if np.hypot(*t) > 1e-6: return t / np.hypot(*t)
    return np.array([1.0, 0.0])


def thickness(cs, polys, ci, i):
    """stroke thickness at an on-curve node, square to the outline there; and the inward normal"""
    p = np.array(cs[ci]["nodes"][i][:2], float); t = tangent(cs[ci], i); n = np.array([-t[1], t[0]])
    if winding(polys, p + 2 * n) == 0: n = -n
    d = ray(polys, p, n)
    return d, n


def cut_lines(contours, stem):
    """(contour, node, node) for every EXPOSED cut: a stroke's visible end (the paren's tips). A round never runs on
    along one. A cut buried in another contour's ink is an overlap seam (the n's arch inside its stem) and is a join,
    so the run-on may meet it there."""
    P = Parts(contours, slant=0.0, stem=stem); ol = P.ol
    offs = []; t = 0
    for c in contours: offs.append(t); t += len(c["nodes"])
    loc = lambda gi: max((ci, gi - o) for ci, o in enumerate(offs) if gi >= o)
    out = set()
    for wi, w_ in enumerate(ol.walls):
        if P.kind.get(wi) != "cut": continue
        for k in w_:
            (ca, a), (cb, b) = loc(ol.segs[k].gi), loc(ol.segs[k].gj)
            mid = [(contours[ca]["nodes"][a][j] + contours[cb]["nodes"][b][j]) / 2 for j in (0, 1)]
            others = flatten([c for ci, c in enumerate(contours) if ci != ca])
            if others and winding(others, mid) != 0: continue      # buried in other ink: a seam, not an end
            out |= {(ca, a, b), (ca, b, a)}
    return out


def italic(g, angle, y0, xh, stem, weights=None, cuts=None):
    K = math.tan(math.radians(angle))
    cs = [dict(c, nodes=[list(q) for q in c["nodes"]]) for c in g["contours"]]
    roman_polys = flatten(g["contours"])
    # B1/B2: which parts turn and which shear comes from wmparts' parts reader, with the quartile ramp at joins
    # every master takes ONE reading (weights passed in, read on the middle master), so the masters interpolate
    weight = [list(w) for w in weights] if weights is not None else part_weights(g["contours"], stem)
    all_w = [x for w in weight for i, x in enumerate(w)]
    round_share = sum(1 for x in all_w if x == 1.0) / max(len(all_w), 1)
    # B1 + B2: straights take the plain shear; rounds a smaller shear, a turn forward and a little height
    pts = np.array([q[:2] for c in cs for q in c["nodes"]], float)
    centre = (pts.min(0) + pts.max(0)) / 2
    centre_it = centre + np.array([K * (centre[1] - y0), 0.0])
    sig = math.tan(math.radians(angle * SHEAR_SHARE)); rho = -math.radians(angle * TURN_SHARE)
    Rm = np.array([[math.cos(rho), -math.sin(rho)], [math.sin(rho), math.cos(rho)]])
    A_round = Rm @ np.array([[1.0, sig], [0.0, TALLER]])
    k = 0
    for ci, c in enumerate(cs):
        for i, q in enumerate(c["nodes"]):
            p = pts[k]; plain = np.array([p[0] + K * (p[1] - y0), p[1]]); rnd = centre_it + A_round @ (p - centre)
            w = weight[ci][i]; v = (1 - w) * plain + w * rnd
            q[0], q[1] = float(v[0]), float(v[1]); k += 1
    # B2: a join between a round part and a straight is not pinned: the round's curve, turned whole and continued past
    # the stem (the parts reader's run-on), is cut where it meets the sheared straight's line, so the join slides
    # along the straight and the exterior turns with its counter.
    for ci, c in (enumerate(cs) if JOIN == "runon" else []):
        N = c["nodes"]; RN = g["contours"][ci]["nodes"]; n = len(N); segs_ = segments(c)
        plain = lambda q: np.array([q[0] + K * (q[1] - y0), q[1]])
        rnd = lambda q: centre_it + A_round @ (np.array(q[:2], float) - centre)
        for b, offs, a in segs_:
            if len(offs) != 2: continue
            for join, far, h_far, h_join in ((b, a, offs[0], offs[1]), (a, b, offs[1], offs[0])):
                if weight[ci][join] != 0.0 or weight[ci][far] == 0.0: continue
                if continues(g["contours"][ci], join): continue   # a smooth join continues the stroke (g's tail): never cut
                # the straight leaving the join on the other side
                # ... never along an exposed cut: that is the stroke's end, not a stem (the paren's tips)
                nxt = [(b2, o2, a2) for b2, o2, a2 in segs_ if not o2 and (a2 == join or b2 == join)
                       and (cuts is None or (ci, b2, a2) not in cuts)]
                if not nxt: continue
                b2, _, a2 = nxt[0]; other = b2 if a2 == join else a2
                la, lb = plain(RN[join]), plain(RN[other])
                Pc = [rnd(RN[far]), rnd(RN[h_far]), rnd(RN[h_join]), rnd(RN[join])]
                cut = join_by_run_on(Pc, la, lb)
                if cut is None: continue
                for idx, v in zip((far, h_far, h_join, join), cut):
                    if idx == far and weight[ci][far] < 1.0: continue
                    N[idx][0], N[idx][1] = float(v[0]), float(v[1])
    # B3: restore the roman's stroke at each smooth round on-curve node, along its own normal, both sides
    for _ in range(2):
        polys = flatten(cs); moves = []
        for ci, c in enumerate(cs):
            for i, q in enumerate(c["nodes"]):
                if q[2] == "o" or weight[ci][i] < 1.0 or not q[3]: continue
                dn, nn = thickness(cs, polys, ci, i); dr, _ = thickness(g["contours"], roman_polys, ci, i)
                if dn is None or dr is None or abs(dn - dr) > 0.6 * dr: continue
                moves.append((ci, i, -nn * (dr - dn) / 2))      # outward by half the shortfall
        # a round's corner between moved nodes moves by the average of its two on-curve neighbours, so the outline
        # moves as a whole and no step forms at a corner
        moved = {(ci, i): m for ci, i, m in moves}
        for ci, c in enumerate(cs):
            N = c["nodes"]; n = len(N); on = [j for j, q in enumerate(N) if q[2] != "o"]
            for idx, i in enumerate(on):
                if N[i][3] or weight[ci][i] < 1.0 or (ci, i) in moved: continue
                nb = [moved.get((ci, on[(idx - 1) % len(on)])), moved.get((ci, on[(idx + 1) % len(on)]))]
                nb = [v for v in nb if v is not None]
                if nb: moves.append((ci, i, sum(nb) / len(nb)))
        N_ = {ci: len(c["nodes"]) for ci, c in enumerate(cs)}
        for ci, i, m in moves:
            N = cs[ci]["nodes"]; n = N_[ci]
            for j in (i, (i - 1) % n, (i + 1) % n):
                if j == i or N[j][2] == "o":
                    N[j][0] += float(m[0]); N[j][1] += float(m[1])
    # B4: re-level every line that is level in the roman (cuts and bars), about its midpoint
    for ci, c in enumerate(cs):
        N = c["nodes"]; RN = g["contours"][ci]["nodes"]
        for b, offs, a in segments(c):
            if offs or abs(RN[a][1] - RN[b][1]) > 0.5: continue
            ym = (N[a][1] + N[b][1]) / 2
            for j in (a, b):
                dy = ym - N[j][1]; N[j][1] = ym
                n = len(N)
                for h in ((j - 1) % n, (j + 1) % n):
                    if N[h][2] == "o": N[h][1] += dy
    # B5: round letters grow a little in height about their middle
    if round_share > 0.7:
        ys = [q[1] for c in cs for q in c["nodes"]]; ym = (min(ys) + max(ys)) / 2
        for c in cs:
            for q in c["nodes"]: q[1] = ym + (q[1] - ym) * (1 + ROUND_GROW)
    width = g["width"]
    # B6: all-round capitals narrow, advance too
    if g["glyph"] in CAPS_ROUND:
        xs = [q[0] for c in cs for q in c["nodes"]]; xm = (min(xs) + max(xs)) / 2; shift = width * CONDENSE / 2
        for c in cs:
            for q in c["nodes"]: q[0] = xm + (q[0] - xm) * (1 - CONDENSE) - shift
        width = round(width * (1 - CONDENSE))
    return dict(g, contours=cs, width=width), round_share
