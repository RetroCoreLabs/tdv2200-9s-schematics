"""Trace the TD720 graphics board (965660) from photos of its two sides.

Simple by design: one script, plain text data files beside it.

  photos (not kept in this repository) -> copper masks -> pads and vias
  -> the two sides lined up -> groups of joined copper -> nets.txt

The photos are the four pictures on the Norsk Data hardware page for board
965660 (component side and solder side). Give their folder with --photos.
Work files go to --work (a temporary folder), never into the repository.
"""
import argparse, json, math, os, re, sys
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# Version B of the board (made by Tandberg Data): bright green tracks on dark green.
TOP = "nd-965660-3.jpg"      # component side
BOT = "nd-965660-4.jpg"      # solder side (seen from behind, so mirrored left-right)


def load(photos, name, mirror=False):
    im = cv2.imread(os.path.join(photos, name))
    if im is None:
        sys.exit("cannot read " + name)
    if mirror:
        im = cv2.flip(im, 1)
    return im


def masks(im, track_thr=6, valley=6):
    """Return (track, silver, cut).
    track  = bright green copper under the lacquer
    silver = bare solder (pads, vias, pin legs)
    cut    = the dark LINES between tracks that lie side by side. Two such tracks are only 3 to
             4 pixels apart, so anything that fills small breaks in a track would also join it
             to its neighbour; the cut is taken away again afterwards. A pixel is on a dark line
             when it is darker than the pixels 2 and 3 steps away on both sides, and at least 7
             such pixels lie in a row along the line (a short break in one track is a spot, not
             a line, and is left alone)."""
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.int32)
    g = im[:, :, 1].astype(np.float32)
    loc = g - cv2.blur(g, (41, 41))          # brighter than the board around it
    silver = (hsv[:, :, 1] < 70) & (hsv[:, :, 2] > 120)
    green = (hsv[:, :, 0] > 35) & (hsv[:, :, 0] < 95) & (hsv[:, :, 1] > 60)
    track = (loc > track_thr) & green & ~silver
    cut = np.zeros(g.shape, np.uint8)
    along = {(0, 1): np.ones((1, 7), np.uint8), (1, 0): np.ones((7, 1), np.uint8),
             (1, 1): np.fliplr(np.eye(5, dtype=np.uint8)), (1, -1): np.eye(5, dtype=np.uint8)}
    for (dx, dy), line in along.items():
        v = np.zeros(g.shape, bool)
        for d in (2, 3):
            a_ = np.roll(g, (d * dy, d * dx), (0, 1))
            b_ = np.roll(g, (-d * dy, -d * dx), (0, 1))
            v |= g < np.minimum(a_, b_) - valley
        cut |= cv2.morphologyEx(v.astype(np.uint8), cv2.MORPH_OPEN, line)
    return track, silver, cut.astype(bool)


S = 3   # the copper is found on a picture enlarged this many times
PITCH = 27.05   # 0.1 inch in pixels of the component side photo (measured by the rows step)
REACH = float(os.environ.get('PCB_REACH', 12.5))  # a track that ends at a hole comes this close to its middle, in pixels
EVEN = float(os.environ.get('PCB_EVEN', 0))        # strength of the contrast evening (0 = off)
CONTRAST = int(os.environ.get('PCB_CONTRAST', 50))   # least difference between board and track for the half-way test to be used
LEVEL = int(os.environ.get('PCB_LEVEL', 70))    # copper = brighter than this many percent of the way from darkest to brightest
GAP = int(os.environ.get('PCB_GAP', 1))        # longest break in a straight track that is filled, in pixels of the photo


def copper_big(im):
    """Copper (tracks and solder) on the photo enlarged S times.
    Enlarging first keeps the 2 to 3 pixel gap between a pad and a track that passes it.
    A pixel is copper when it is brighter than half way between the darkest and the brightest
    spot within about 1.5 mm of it. Where that small area is all one brightness (inside a wide
    track, or on bare board) the test falls back to "brighter than the board around it".
    Returns (copper, greenish) at the enlarged size."""
    big = cv2.resize(im, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC)
    g = big[:, :, 1]
    if EVEN:
        # even out the contrast over the board: near the edges the board is pale and a track
        # stands out only 20 to 30 steps, in the middle 80 and more
        g = cv2.createCLAHE(clipLimit=EVEN, tileGridSize=(max(2, g.shape[0] // (64 * S)), max(2, g.shape[1] // (64 * S)))).apply(g)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (15 * S, 15 * S))
    hsv = cv2.cvtColor(big, cv2.COLOR_BGR2HSV)
    greenish = (hsv[:, :, 0] > 35) & (hsv[:, :, 0] < 95) & (hsv[:, :, 1] > 60)
    # "brightest" is taken among the GREEN pixels only: solder is far brighter than a track, and
    # measured against solder a track next to a pad would count as dark
    hi = cv2.dilate(np.where(greenish, g, 0).astype(np.uint8), k).astype(np.int16)
    # darkest: from a slightly blurred picture, so the thin black shadow at a pad's edge does not
    # pull the half-way level down and let the glow between two pads count as copper
    lo = cv2.erode(cv2.blur(g, (4 * S, 4 * S)), k).astype(np.int16)
    mid = lo + ((hi - lo) * LEVEL) // 100
    wide = cv2.blur(g, (61 * S, 61 * S)).astype(np.int16)
    gi = g.astype(np.int16)
    cop = np.where(hi - lo > CONTRAST, gi > mid, gi > wide + 8).astype(np.uint8)
    # Fill breaks in a track, but only ALONG a straight piece of track: for each of the four
    # directions (across, up-down, the two diagonals) keep the copper that holds a straight line
    # of 5 pixels of the photo in that direction, and close gaps of up to GAP pixels along the
    # same direction. A line laid along a track can never reach the track beside it.
    # Only thin copper takes part: pads, vias and wide tracks (anything a 6 pixel disc fits in)
    # are left out, with 2 pixels round them, so two pads side by side are never bridged.
    thick = cv2.morphologyEx(cop, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (6 * S, 6 * S)))
    thick = cv2.dilate(thick, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (4 * S + 1, 4 * S + 1)))
    thin = cop & (1 - thick)
    n = 5 * S
    g_ = GAP * S
    for mk in (lambda L: np.ones((1, L), np.uint8), lambda L: np.ones((L, 1), np.uint8),
               lambda L: np.eye(L, dtype=np.uint8), lambda L: np.fliplr(np.eye(L, dtype=np.uint8))):
        straight = cv2.morphologyEx(thin, cv2.MORPH_OPEN, mk(n))
        cop |= cv2.morphologyEx(straight, cv2.MORPH_CLOSE, mk(g_))
    return cop.astype(bool), greenish


def wide_copper(im):
    """Copper 10 pixels wide or more (the supply rails) on the photo enlarged S times.
    copper_big at its tight settings leaves a wide rail in pieces: a rail's brightness is uneven
    and parts of it fall under the tight level. Here the same half-way test is used at its
    middle level (brighter than half way between the darkest and the brightest green spot
    within 1.5 mm), and only what a 10 pixel disc fits in is kept, which no thin track is.
    The half-way test keeps the dark line between two rails that run 3 pixels apart (seen under
    U48) and between two solder pads side by side (seen at the supply plug J1). Two simpler
    tests were tried and joined those: "brighter than the board around it", and growing the
    rails by 2.5 pixels to reach the solder points on them."""
    big = cv2.resize(im, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC)
    g = big[:, :, 1]
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (15 * S, 15 * S))
    hsv = cv2.cvtColor(big, cv2.COLOR_BGR2HSV)
    greenish = (hsv[:, :, 0] > 35) & (hsv[:, :, 0] < 95) & (hsv[:, :, 1] > 60)
    hi = cv2.dilate(np.where(greenish, g, 0).astype(np.uint8), k).astype(np.int16)
    lo = cv2.erode(cv2.blur(g, (4 * S, 4 * S)), k).astype(np.int16)
    cop = ((hi - lo > 50) & (g.astype(np.int16) > lo + (hi - lo) // 2)).astype(np.uint8)
    rails = cv2.morphologyEx(cop, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (10 * S, 10 * S)))
    # A solder point on a rail has a dark rim, which cuts the rail on both sides of it. Fill
    # breaks of up to RAIL_GAP pixels ALONG a rail only: across-running pieces (30 pixels or more
    # long across) are filled across, up-down pieces up-down. Filling up-down between two rails
    # that run across, 3 pixels apart, would join them; this cannot.
    # A break is filled only when more than half of it is copper or solder already (the solder
    # point with its two rims). A stretch of bare board between two rails in line stays open.
    for long_, gap in ((np.ones((1, 30 * S), np.uint8), np.ones((1, RAIL_GAP * S), np.uint8)),
                       (np.ones((30 * S, 1), np.uint8), np.ones((RAIL_GAP * S, 1), np.uint8))):
        along = cv2.morphologyEx(rails, cv2.MORPH_OPEN, long_)
        fill = cv2.morphologyEx(along, cv2.MORPH_CLOSE, gap) & (1 - along)
        n, lab = cv2.connectedComponents(fill, connectivity=4)
        area = np.bincount(lab.ravel(), minlength=n)
        solid = np.bincount(lab.ravel(), weights=cop.ravel(), minlength=n)
        keep = solid > 0.5 * area
        keep[0] = False
        rails |= keep[lab].astype(np.uint8)
    return rails.astype(bool)


def rail_name(pin_name):
    """'GND' or '+5V' for a supply pin's name, None for a name not known."""
    plain = re.sub(r"[_{}]", "", pin_name).upper()
    return "GND" if plain in ("GND", "VSS") else "+5V" if plain in ("VCC", "VDD") else None


def blobs(silver, amin, amax):
    """Centres of solder blobs (pads, vias, pin legs) by size."""
    n, lab, st, cen = cv2.connectedComponentsWithStats(silver.astype(np.uint8), 8)
    out = []
    for i in range(1, n):
        a = st[i, cv2.CC_STAT_AREA]
        w, h = st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT]
        if amin <= a <= amax and w < 45 and h < 45:
            out.append((cen[i][0], cen[i][1], a))
    return np.array(out, dtype=np.float32)


def match(src, dst, H, tol):
    """Pairs (i, j): src point i mapped through H lies within tol of dst point j."""
    p = cv2.perspectiveTransform(src[:, :2].reshape(-1, 1, 2), H).reshape(-1, 2)
    pairs = []
    # coarse grid for speed
    cell = 32
    grid = {}
    for j, (x, y, _a) in enumerate(dst):
        grid.setdefault((int(x) // cell, int(y) // cell), []).append(j)
    for i, (x, y) in enumerate(p):
        best, bd = -1, tol * tol
        cx, cy = int(x) // cell, int(y) // cell
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for j in grid.get((gx, gy), ()):
                    d = (dst[j, 0] - x) ** 2 + (dst[j, 1] - y) ** 2
                    if d < bd:
                        best, bd = j, d
        if best >= 0:
            pairs.append((i, best))
    return pairs


def register(bot_pts, top_pts, seeds_bot, seeds_top):
    """Homography from the mirrored solder photo to the component photo."""
    H, _ = cv2.findHomography(np.float32(seeds_bot), np.float32(seeds_top))
    # the seeds are rough: slide to the best fit first
    best = (0, 0, 0)
    for dx in range(-48, 49, 4):
        for dy in range(-48, 49, 4):
            T = np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1]], dtype=np.float64)
            n = len(match(bot_pts, top_pts, T @ H, 5))
            if n > best[0]:
                best = (n, dx, dy)
    n, dx, dy = best
    H = np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1]], dtype=np.float64) @ H
    print("slide", dx, dy, "matches", n)
    for tol in (8, 6, 5, 4, 4):
        pairs = match(bot_pts, top_pts, H, tol)
        s = np.float32([bot_pts[i, :2] for i, _ in pairs])
        d = np.float32([top_pts[j, :2] for _, j in pairs])
        H, inl = cv2.findHomography(s, d, cv2.RANSAC, 3.0)
        p = cv2.perspectiveTransform(s.reshape(-1, 1, 2), H).reshape(-1, 2)
        err = np.sqrt(((p - d) ** 2).sum(1))
        print("tol", tol, "pairs", len(pairs), "inliers", int(inl.sum()),
              "median err %.2f px, 95%% %.2f px" % (np.median(err), np.percentile(err, 95)))
    return H


def poly_terms(p, w, h):
    x = p[:, 0] / w - 0.5
    y = p[:, 1] / h - 0.5
    return np.stack([np.ones_like(x), x, y, x * x, x * y, y * y,
                     x ** 3, x * x * y, x * y * y, y ** 3], 1)


class Mapper:
    """Solder photo (mirrored) -> component photo: a homography plus a small smooth
    correction, because a phone lens bends the picture a little."""

    def __init__(self, H, cx, cy, w, h):
        self.H, self.cx, self.cy, self.w, self.h = H, cx, cy, w, h

    def __call__(self, pts):
        p = cv2.perspectiveTransform(np.float32(pts)[:, :2].reshape(-1, 1, 2), self.H).reshape(-1, 2)
        T = poly_terms(p, self.w, self.h)
        return p + np.stack([T @ self.cx, T @ self.cy], 1)


def nearest(p, dst, tol):
    cell = 32
    grid = {}
    for j in range(len(dst)):
        grid.setdefault((int(dst[j, 0]) // cell, int(dst[j, 1]) // cell), []).append(j)
    pairs = []
    for i, (x, y) in enumerate(p):
        best, bd = -1, tol * tol
        cx, cy = int(x) // cell, int(y) // cell
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for j in grid.get((gx, gy), ()):
                    d = (dst[j, 0] - x) ** 2 + (dst[j, 1] - y) ** 2
                    if d < bd:
                        best, bd = j, d
        if best >= 0:
            pairs.append((i, best))
    return pairs


def refine(H, bot_pts, top_pts, w, h):
    m = Mapper(H, np.zeros(10), np.zeros(10), w, h)
    for tol in (6, 5, 4, 3.5, 3.5):
        p = m(bot_pts)
        pairs = nearest(p, top_pts, tol)
        i = np.array([a for a, _ in pairs]); j = np.array([b for _, b in pairs])
        base = cv2.perspectiveTransform(bot_pts[i, :2].reshape(-1, 1, 2), H).reshape(-1, 2)
        T = poly_terms(base, w, h)
        d = top_pts[j, :2] - base
        m.cx = np.linalg.lstsq(T, d[:, 0], rcond=None)[0]
        m.cy = np.linalg.lstsq(T, d[:, 1], rcond=None)[0]
        err = np.sqrt(((m(bot_pts[i]) - top_pts[j, :2]) ** 2).sum(1))
        print("refine tol", tol, "pairs", len(pairs),
              "median err %.2f px, 95%% %.2f px" % (np.median(err), np.percentile(err, 95)))
    return m


def cmd_register(a):
    top = load(a.photos, TOP)
    bot = load(a.photos, BOT, mirror=True)
    print("top", top.shape, "bot", bot.shape)
    _tt, ts, _c = masks(top)
    _bt, bs, _c = masks(bot)
    tp = blobs(ts, 25, 900)
    bp = blobs(bs, 60, 900)
    print("solder blobs: top", len(tp), "bot", len(bp))
    seeds = json.load(open(os.path.join(HERE, "seeds.json")))
    H = register(bp, tp, seeds["bot_mirrored"], seeds["top"])
    m = refine(H, bp, tp, top.shape[1], top.shape[0])
    np.savez(os.path.join(a.work, "map.npz"), H=m.H, cx=m.cx, cy=m.cy, w=m.w, h=m.h, bot_blobs=bp, top_blobs=tp)
    # picture to look at: top photo with the solder side's blobs drawn on it
    vis = top.copy()
    p = m(bp)
    for x, y in p:
        cv2.circle(vis, (int(x), int(y)), 7, (0, 0, 255), 1)
    cv2.imwrite(os.path.join(a.work, "register_check.jpg"), vis)


def load_map(work):
    z = np.load(os.path.join(work, "map.npz"))
    return Mapper(z["H"], z["cx"], z["cy"], float(z["w"]), float(z["h"])), z["bot_blobs"], z["top_blobs"]


def find_rows(p, pitch, tol=4.5):
    """Chains of points on one line, one pin pitch apart (a row of chip pins)."""
    order = np.argsort(p[:, 0])
    right = {}
    for i in order:
        best, bd = -1, 1e9
        for j in order:
            dx = p[j, 0] - p[i, 0]
            if abs(dx - pitch) < tol and abs(p[j, 1] - p[i, 1]) < tol:
                d = abs(dx - pitch) + abs(p[j, 1] - p[i, 1])
                if d < bd:
                    best, bd = j, d
        if best >= 0:
            right[i] = best
    has_left = set(right.values())
    rows = []
    for i in order:
        if i in right and i not in has_left:
            r = [i]
            while r[-1] in right:
                r.append(right[r[-1]])
            rows.append(r)
    return rows


def cmd_rows(a):
    """Find rows of pads and pair them into chips; write an overview picture with numbers."""
    m, bp, _tp = load_map(a.work)
    p = m(bp)
    # pin pitch: the most common gap between side-by-side neighbours
    gaps = []
    for i in range(len(p)):
        d = p[:, 0] - p[i, 0]
        ok = (d > 15) & (d < 45) & (np.abs(p[:, 1] - p[i, 1]) < 4)
        if ok.any():
            gaps.append(d[ok].min())
    hist, edges = np.histogram(gaps, bins=60, range=(15, 45))
    k = hist.argmax()
    near = [g for g in gaps if abs(g - (edges[k] + 0.25)) < 2]
    pitch = float(np.median(near))
    print("pin pitch %.2f px (0.1 inch), so %.2f px per mm" % (pitch, pitch / 2.54))
    rows = find_rows(p, pitch)
    rows = [r for r in rows if len(r) >= 3]
    used = set()
    chips = []
    for ia, ra in enumerate(rows):
        if ia in used:
            continue
        for ib, rb in enumerate(rows):
            if ib == ia or ib in used or len(rb) != len(ra):
                continue
            dy = p[rb[0], 1] - p[ra[0], 1]
            dx = p[rb[0], 0] - p[ra[0], 0]
            for width in (3, 6):
                if abs(dy - width * pitch) < 7 and abs(dx) < 7:
                    chips.append((ra, rb, width))
                    used.add(ia); used.add(ib)
                    break
            if ia in used:
                break
    singles = [r for i, r in enumerate(rows) if i not in used]
    chips.sort(key=lambda c: (round(p[c[0][0], 1] / (4 * pitch)), p[c[0][0], 0]))
    print("chips (two rows):", len(chips), " single rows:", len(singles))
    top = load(a.photos, TOP)
    out = []
    for n, (ra, rb, width) in enumerate(chips):
        x0, y0 = p[ra[0]]; x1, y1 = p[rb[-1]]
        out.append({"id": n, "pins": 2 * len(ra), "wide": width == 6,
                    "upper": [[float(p[i, 0]), float(p[i, 1])] for i in ra],
                    "lower": [[float(p[i, 0]), float(p[i, 1])] for i in rb]})
        cv2.rectangle(top, (int(x0) - 8, int(y0) - 8), (int(x1) + 8, int(y1) + 8), (0, 0, 255), 3)
        cv2.putText(top, "%d:%d" % (n, 2 * len(ra)), (int(x0) + 10, int((y0 + y1) / 2) + 14),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 255, 255), 4)
    srows = []
    for n, r in enumerate(singles):
        x0, y0 = p[r[0]]; x1, y1 = p[r[-1]]
        srows.append({"id": n, "pins": len(r), "at": [[float(p[i, 0]), float(p[i, 1])] for i in r]})
        cv2.rectangle(top, (int(x0) - 8, int(y0) - 8), (int(x1) + 8, int(y1) + 8), (255, 0, 255), 3)
        cv2.putText(top, "s%d:%d" % (n, len(r)), (int(x0), int(y0) - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 3)
    json.dump({"pitch": pitch, "chips": out, "rows": srows}, open(os.path.join(a.work, "rows.json"), "w"))
    cv2.imwrite(os.path.join(a.work, "rows.jpg"), top)
    for c in out:
        print(c["id"], c["pins"], "wide" if c["wide"] else "", "x %.0f y %.0f" % tuple(c["upper"][0]))


def read_board():
    """Read board.txt. Returns (chips, points).
    chips  = the two-row chips (DIP), each with the position of its top left pad
    points = (name, x, y) for every pad of the other parts: rows, columns and single pads"""
    parts, points = [], []
    for line in open(os.path.join(HERE, "board.txt"), encoding="utf-8-sig"):
        line = line.split("#")[0].split()
        if len(line) == 4 and line[0] == "pin":
            points.append((line[1], float(line[2]), float(line[3])))
        elif len(line) >= 5:
            ref, n, x, y = line[0], int(line[2]), float(line[3]), float(line[4])
            lay = line[5] if len(line) > 5 else "dip"
            if lay in ("dip", "wide"):
                parts.append({"ref": ref, "type": line[1], "pins": n, "x": x, "y": y, "wide": lay == "wide"})
            elif lay == "row":                       # one row, numbered from the left
                points += [("%s-%d" % (ref, k + 1), x + k * PITCH, y) for k in range(n)]
            elif lay == "col":                       # one column, numbered from the top
                points += [("%s-%d" % (ref, k + 1), x, y + k * PITCH) for k in range(n)]
            elif lay == "col2":                      # two columns: L1.. and R1.. from the top
                for k in range(n // 2):
                    points.append(("%s-L%d" % (ref, k + 1), x, y + k * PITCH))
                    points.append(("%s-R%d" % (ref, k + 1), x + PITCH, y + k * PITCH))
            else:
                sys.exit("board.txt: unknown layout " + lay)
    return parts, points


def place_pads(parts, p, pitch):
    """Name the pads of every chip. p = solder side blobs in component photo pixels.
    Returns a list of (name, top_xy, blob index or -1)."""
    pads = []
    for c in parts:
        half = c["pins"] // 2
        rows = (("upper", c["y"]), ("lower", c["y"] + (6 if c["wide"] else 3) * pitch))
        for which, y0 in rows:
            x, y = c["x"], y0
            for k in range(half):
                d = (p[:, 0] - x) ** 2 + (p[:, 1] - y) ** 2
                j = int(d.argmin())
                if d[j] < 9 * 9:
                    x, y = float(p[j, 0]), float(p[j, 1])     # follow the real pads along the row
                else:
                    j = -1
                pin = c["pins"] - k if which == "upper" else k + 1
                pads.append(("%s-%d" % (c["ref"], pin), (x, y), j))
                x += pitch
    return pads


class Groups:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, i):
        while self.p[i] != i:
            self.p[i] = self.p[self.p[i]]
            i = self.p[i]
        return i

    def join(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b:
            self.p[b] = a


SLIVER = float(os.environ.get('PCB_SLIVER', 1))   # solder side: copper thinner than this many pixels joins nothing (at 1.67 thin tracks broke: 32 fewer pins traced)
RAIL_GAP = int(os.environ.get('PCB_RAIL_GAP', 45))   # a break in a supply rail this long (a solder point and its two rims) is filled along the rail
MISS = float(os.environ.get('PCB_MISS', 6))     # a track "points at" a hole when its line passes this close to the hole's middle, in pixels
LOOK = 18      # how far round a hole the track pieces are looked at, in pixels


def track_ends(tlab, x, y):
    """The track groups that end at the hole at (x, y) on the component side.
    Each group's pixels within LOOK pixels of the hole are taken; a straight line is laid through
    them along their long direction; the group ends at the hole when that line passes within MISS
    pixels of the hole's middle and the group comes within REACH pixels of it."""
    R = int(LOOK * S)
    cx, cy = int(round(S * x)), int(round(S * y))
    win = tlab[cy - R:cy + R + 1, cx - R:cx + R + 1]
    if win.shape != (2 * R + 1, 2 * R + 1):
        return []
    ys, xs = np.nonzero(win)
    if len(ys) == 0:
        return []
    L = win[ys, xs]
    dx, dy = (xs - R) / S, (ys - R) / S
    keep = dx * dx + dy * dy <= LOOK * LOOK
    out = []
    for g in np.unique(L[keep]):
        m = keep & (L == g)
        if m.sum() < 6 * S * S:
            continue
        px, py = dx[m], dy[m]
        near = np.sqrt((px * px + py * py).min())
        if near > REACH:
            continue
        mx, my = px.mean(), py.mean()
        w, v = np.linalg.eigh(np.cov(np.vstack([px - mx, py - my])))
        if w[1] < 3 * w[0]:                     # a blob with no long direction: a wide track
            if near <= 9.5:
                out.append(int(g))
            continue
        d = v[:, 1]
        if abs(mx * d[1] - my * d[0]) <= MISS:
            out.append(int(g))
    return out


def in_column(tlab, x, y, out, half_width, off_centre, tip=False):
    """Tracks that run up-down in the column that starts at (x, y) and goes outwards from a pin
    row (out = +1 down, -1 up), from 6 to 28 pixels out. A track counts when it is 6 pixels or
    more long in that stretch and its middle lies within off_centre pixels of the column's
    middle. Returns [(group, x of its middle)], left to right.

    tip=True is for a pad: the track must also END in the column. Its end nearest the pin row
    (the last 4 pixels of it, looked for 8 pixels to each side of the column as well) must lie
    within off_centre of the middle. Seen between memory chips U43 and U49: the track from U43
    pin 7 comes down in line with U49 pin 12, then steps 10 pixels to the left and goes in
    under U49 beside that pad. Without this test it was joined to the pad."""
    cx, cy = int(round(S * x)), int(round(S * y))
    ya, yb = sorted((cy + out * 6 * S, cy + out * 28 * S))
    x0 = cx - int(half_width * S)
    win = tlab[max(0, ya):yb + 1, x0:cx + int(half_width * S) + 1]
    ys, xs = np.nonzero(win)
    res = []
    if len(ys):
        L = win[ys, xs]
        for g in np.unique(L):
            m = L == g
            if m.sum() >= 6 * S * S and ys[m].max() - ys[m].min() >= 6 * S:
                mid = (xs[m].mean() + x0) / S - x
                if abs(mid) > off_centre:
                    continue
                if tip:
                    wx0 = cx - int((half_width + 8) * S)
                    wide = tlab[max(0, ya):yb + 1, wx0:cx + int((half_width + 8) * S) + 1]
                    wy, wxs = np.nonzero(wide == g)
                    near = (wy >= wy.max() - 4 * S) if out < 0 else (wy <= wy.min() + 4 * S)
                    if abs((wxs[near].mean() + wx0) / S - x) > off_centre:
                        continue
                res.append((mid, int(g)))
    res.sort()
    return [(g, mid) for mid, g in res]


def label_at(lab, x, y, r=3):
    """The copper group at a point: the most common group number in a small window."""
    x, y, r = int(round(S * x)), int(round(S * y)), S * r
    w = lab[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].ravel()
    w = w[w > 0]
    if len(w) == 0:
        return 0
    v, n = np.unique(w, return_counts=True)
    return int(v[n.argmax()])


def slot_label(lab, x, y):
    """The track group that crosses the point in between two pins, just outside the pin row."""
    x, y = int(round(S * x)), int(round(S * y))
    w = lab[y - S:y + S + 1, x - 3 * S:x + 3 * S + 1].ravel()
    w = w[w > 0]
    if len(w) < 3 * S * S:
        return 0
    v, n = np.unique(w, return_counts=True)
    return int(v[n.argmax()])


# The runs of finding copper, the loosest first; the tightest run comes after these and is the
# base. Each is a set of settings that differ from the tightest ones (which are: copper is what
# is brighter than 70 % of the way from dark to bright, breaks of 1 pixel filled, contrast not
# evened out).
LOOSE_RUNS = [{"LEVEL": 50, "GAP": 4, "EVEN": 4.0}, {"LEVEL": 50, "GAP": 4, "EVEN": 2.0}, {"LEVEL": 50, "GAP": 4},
              {"LEVEL": 60, "GAP": 1}]


def read_signals():
    """{pin: signal name} from inferred.txt."""
    out = {}
    path = os.path.join(HERE, "inferred.txt")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.split("#")[0].strip()
            if line:
                f = [s.strip() for s in line.split("|")]
                for p in f[1].split():
                    out[p] = f[0]
    return out


def read_by_eye():
    """{pin: [number of each "apart" reading it is in]} from by-eye.txt."""
    out = {}
    path = os.path.join(HERE, "by-eye.txt")
    if os.path.exists(path):
        n = 0
        for line in open(path, encoding="utf-8-sig"):
            f = [s.strip() for s in line.split("#")[0].split("|")]
            if len(f) >= 2 and f[0] == "apart":
                n += 1
                for p in f[1].split():
                    out.setdefault(p, []).append(n)
            elif len(f) >= 2 and f[0] in ("bare", "bare-in", "bare-out", "bare-top", "track", "join", "straight"):
                pass                                 # read by read_bare()
            elif line.split("#")[0].strip():
                sys.exit("by-eye.txt: line not understood: " + line.strip())
    return out


def read_bare():
    """{pin: side} from the "bare" readings of by-eye.txt: pads where the bright strip leaving
    the pad on the solder side is the chip's bent-over leg and not a track. Side "bare": no track
    leaves the pad at all; "bare-in": none on the side towards the chip's other pin row;
    "bare-out": none on the side away from it. "bare-top" is about the other side of the board:
    no track ends on this pad on the component side (a track seen to pass beside the pad and run
    in under the chip was taken for one that ends on it)."""
    out = {}
    path = os.path.join(HERE, "by-eye.txt")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8-sig"):
            f = [s.strip() for s in line.split("#")[0].split("|")]
            if len(f) >= 2 and f[0] in ("bare", "bare-in", "bare-out", "bare-top"):
                for p in f[1].split():
                    out[p] = f[0]
    return out


def read_tracks():
    """The "track" readings of by-eye.txt: [(pin, side, x, y)]. A reading says: the track that
    runs through the point (x, y) ends on this pad. Side "top" = component side, the point in
    pixels of the component photo; "bot" = solder side, in pixels of the mirrored solder photo
    (the frame "pcbtrace.py look" shows). The stretch of a track next to its pad is often too
    dim, or hidden by the leg, for the program to join the two; the eye sees it."""
    out = []
    path = os.path.join(HERE, "by-eye.txt")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8-sig"):
            f = [s.strip() for s in line.split("#")[0].split("|")]
            if len(f) >= 3 and f[0] == "track":
                side, xy = f[2].split()
                if side not in ("top", "bot"):
                    sys.exit("by-eye.txt: side must be top or bot: " + line.strip())
                x, y = xy.split(",")
                out.append((f[1], side, float(x), float(y)))
    return out


def read_straight():
    """The "straight" readings of by-eye.txt: {side: [(x0, y0, x1, y1)]}. A reading says: in this
    box of the photo every track runs straight through (seen by eye; used for the ink stamp)."""
    out = {"top": [], "bot": []}
    path = os.path.join(HERE, "by-eye.txt")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8-sig"):
            f = [s.strip() for s in line.split("#")[0].split("|")]
            if len(f) >= 3 and f[0] == "straight":
                side, x0, y0, x1, y1 = f[1].split() + f[2].replace(",", " ").split()
                out[side].append((float(x0), float(y0), float(x1), float(y1)))
    return out


def read_joins():
    """The "join" readings of by-eye.txt: [[pin, pin, ...]]. A reading says: these pads are on one
    track, followed by eye on the enlarged photos from end to end (through any holes on the
    way). Used where the program cannot follow the track itself."""
    out = []
    path = os.path.join(HERE, "by-eye.txt")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8-sig"):
            f = [s.strip() for s in line.split("#")[0].split("|")]
            if len(f) >= 2 and f[0] == "join":
                out.append(f[1].split())
    return out


def follow_tracks(im, centres, names, skip, legs=None, only=None, paths=None, straight=(), lanes=None):
    """Follow every track of one photo from hole to hole along its bright middle line.

    The other way of finding copper (copper_big) asks of every pixel "is this copper?" and then
    takes touching pixels as one track. On these photos two tracks side by side then run
    together, or a thin track falls apart. Here one track is walked instead: from the point
    where it leaves a hole, step by step, always onto the brightest point ahead, kept on the
    middle of the track. A walk has one track under it and cannot widen into the next.

    im       the photo (the solder side mirrored)
    centres  the middle of every hole on this photo
    names    their names
    skip     hole name -> function(dx, dy) that says "no track leaves this hole this way"
             (the by-eye readings "bare")
    legs     component side only: hole index -> (ox, oy), the direction away from the chip body,
             for every chip pin. Seen from above a chip pin hides its own solder point: the track
             comes up to the pin and stops at the dark shoulder of the leg, 10 to 12 pixels from
             the middle of the hole (seen at the Z80, U47 pins 23 to 33). So for these:
               - a track leaves the pin where a green ridge crosses a circle of 14 pixels within
                 35 degrees of "away from the chip"; nothing is asked about solder;
               - a walk that is lost within 18 pixels of the pin's hole, no more than 5 pixels
                 to the side of the pin's column, and heading for the chip, ends on that pin
                 ("chip pin"). A track that steps aside and runs in under the chip between two
                 pins is lost half a pin step (13 pixels) to the side, and ends on no pin.
    straight boxes (x0, y0, x1, y1) of this photo in which, by eye, every track runs straight
             through (the by-eye readings "straight": the ink stamp). Inside one a walk keeps
             the direction it came in with and is neither steered nor counted as lost.
    Returns [(from index, to index or None, length in pixels, how it ended, (x, y) of the end)].
    "How it ended" is "solder" for a walk that is used; "start not confirmed" is explained below.

    Where a track leaves a hole: see leaves() below.
    A walk ends on solder (a hole: the nearest within 18 pixels), or is lost when it is off the
    copper for 5 steps: darker than 40 % of the way from the darkest to the brightest green
    spot within 15 pixels."""
    g = cv2.GaussianBlur(im[:, :, 1].astype(np.float32), (0, 0), 0.7)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    silver = (hsv[:, :, 1] < 70) & (hsv[:, :, 2] > 120)
    green = (hsv[:, :, 0] > 35) & (hsv[:, :, 0] < 95) & (hsv[:, :, 1] > 60)
    dull = (hsv[:, :, 1] < 60) & (hsv[:, :, 2] >= 60) & ~silver      # solder in the shade
    # darkest and brightest are taken within 15 pixels: wider than a stroke of the ink stamp, so
    # that a track under ink is measured against the clean track beside the stroke and counts
    # as dark. (Within 7 pixels the level sank with the ink and a walk wandered along a stroke.)
    k15 = np.ones((31, 31), np.uint8)
    lo = cv2.erode(cv2.blur(g, (3, 3)), k15)
    hi = cv2.dilate(np.where(green, g, 0).astype(np.float32), k15)
    level = lo + 0.4 * (hi - lo)
    flat = (hi - lo) < 30                        # nothing but board, or nothing but copper, around
    hx = np.array(centres, float)
    h_, w_ = g.shape
    legs = legs or {}
    leg_ids = np.array(sorted(legs), int)
    # Component side: where exactly is the column of each chip pin? The hole positions come from
    # the solder side and are up to 4 pixels off here, and that matters: a pad's own track leaves
    # in the pin's column, while a track that only passes the pad, on its way in under the chip,
    # runs 10 pixels to the side of it (measured between U52 and U59: own tracks 0 to 1 pixel
    # from the true column, passing ones 10 to 11, the ones midway between two pins 13 to 16).
    # The true column shows as the small blob of solder on the outer side of the leg. Its place
    # across the column is measured for every pin (3 to 13 pixels out, 9 to both sides), and the
    # middle value of a chip's row moves all pins of that row (one pin's blob can be lopsided;
    # a row shares one error). A row with fewer than 3 readable pins is left where it is.
    rows_ = {}
    for i_ in legs:
        ox, oy = legs[i_]
        ss = []
        for t_ in range(3, 14):
            for s_ in range(-9, 10):
                xi, yi = int(round(hx[i_][0] + t_ * ox - s_ * oy)), int(round(hx[i_][1] + t_ * oy + s_ * ox))
                if 0 <= xi < w_ and 0 <= yi < h_ and silver[yi, xi]:
                    ss.append(s_)
        key_ = (names[i_].split("-")[0], round(ox), round(oy))
        rows_.setdefault(key_, []).append((i_, float(np.mean(ss)) if len(ss) >= 12 else None))
    for key_, row_ in rows_.items():
        seen_ = [v for _i, v in row_ if v is not None]
        if len(seen_) < 3:
            continue
        off_ = float(np.median(seen_))
        for i_, _v in row_:
            ox, oy = legs[i_]
            hx[i_] = (hx[i_][0] - off_ * oy, hx[i_][1] + off_ * ox)

    def on_leg(x, y, dx, dy, i):
        """The chip pin a walk lost at (x, y), heading (dx, dy), has run up to; or None."""
        if len(leg_ids) == 0:
            return None
        d = np.hypot(hx[leg_ids, 0] - x, hx[leg_ids, 1] - y)
        for n_ in np.argsort(d)[:2]:
            j = int(leg_ids[n_])
            if j == i or d[n_] > 18:
                continue
            ox, oy = legs[j]
            side = abs((x - hx[j][0]) * -oy + (y - hx[j][1]) * ox)       # distance from the pin's column
            if side <= 5 and dx * -ox + dy * -oy > 0.5:
                return j
        return None

    def at(x, y):
        x0, y0 = int(math.floor(x)), int(math.floor(y))
        if not (1 <= x0 < w_ - 2 and 1 <= y0 < h_ - 2):
            return 0.0
        fx, fy = x - x0, y - y0
        return float(g[y0, x0] * (1 - fx) * (1 - fy) + g[y0, x0 + 1] * fx * (1 - fy)
                     + g[y0 + 1, x0] * (1 - fx) * fy + g[y0 + 1, x0 + 1] * fx * fy)

    def ridge(x, y, dx, dy):
        return at(x, y) - max(at(x - 3 * dy, y + 3 * dx), at(x + 3 * dy, y - 3 * dx))

    # Which hole a walk has ended on: the one whose solder it ran into. Every blob of solder
    # gets a number; a hole belongs to the blob under its middle (the commonest within 3 pixels).
    _ns, slab, sstat, _sc = cv2.connectedComponentsWithStats(silver.astype(np.uint8), connectivity=8)
    blob_area = sstat[:, cv2.CC_STAT_AREA]
    # Component side: a hole that lies under a chip, between its two rows of pins, cannot be
    # seen. What shows at its place is the chip, or the white paper label on an EPROM, and that
    # label counts as "silver". Seen under U53: the hole 19 pixels above pin 6, in between the
    # rows, was joined to pin 6 "by one blob of solder" - the blob was the label. Such a hole
    # starts no walk, ends none and takes no short link on this side.
    hidden = np.zeros(len(names), bool)
    if legs:
        box = {}                                 # chip -> [x0, y0, x1, y1] over its pin holes
        for i_ in legs:
            b_ = box.setdefault(names[i_].split("-")[0], [1e9, 1e9, -1e9, -1e9])
            b_[0], b_[1] = min(b_[0], hx[i_][0]), min(b_[1], hx[i_][1])
            b_[2], b_[3] = max(b_[2], hx[i_][0]), max(b_[3], hx[i_][1])
        for x0_, y0_, x1_, y1_ in box.values():
            # 8 pixels in from the rows (a pin's own pad stays in sight), 13 out past the end pins
            if x1_ - x0_ >= y1_ - y0_:
                x0_, x1_, y0_, y1_ = x0_ - 13, x1_ + 13, y0_ + 8, y1_ - 8
            else:
                x0_, x1_, y0_, y1_ = x0_ + 8, x1_ - 8, y0_ - 13, y1_ + 13
            inside = (hx[:, 0] > x0_) & (hx[:, 0] < x1_) & (hx[:, 1] > y0_) & (hx[:, 1] < y1_)
            hidden |= inside
        for i_ in legs:
            hidden[i_] = False
    blob_of = []
    for n_, (cx, cy) in enumerate(hx):
        if hidden[n_]:
            blob_of.append(0)
            continue
        xi, yi = int(round(cx)), int(round(cy))
        w = slab[max(0, yi - 3):yi + 4, max(0, xi - 3):xi + 4].ravel()
        w = w[w > 0]
        blob_of.append(int(np.bincount(w).argmax()) if len(w) else 0)
    holes_of_blob = {}
    for n_, b_ in enumerate(blob_of):
        if b_:
            holes_of_blob.setdefault(b_, []).append(n_)

    def nearest_other(x, y, i):
        """(hole, distance) for a walk that ended on solder at (x, y); distance 1e9 = names no hole.
        One hole in the blob of solder under the end: that hole. Several (two pads run together):
        the nearest, when no other is within 6 pixels of as near. A blob with no hole in it: the
        nearest hole within 18 pixels, by the same 6 pixel rule."""
        xi, yi = int(round(x)), int(round(y))
        w = slab[yi - 1:yi + 2, xi - 1:xi + 2].ravel()
        w = w[w > 0]
        if len(w):
            # (never a chip pin on the component side: the wide shoulder of its leg is "solder"
            # too, and a track that runs in under the chip beside the pad ends on it. Seen at
            # U59: the track from U52 pin 8 goes in between pins 12 and 13 and was named pin 12.
            # Such a pin is named by its column alone, in on_leg.)
            cand = [j for j in holes_of_blob.get(int(np.bincount(w).argmax()), []) if j != i and j not in legs]
            if len(cand) == 1:
                return cand[0], 0.0
            if len(cand) > 1:
                dd = sorted((float(np.hypot(hx[j][0] - x, hx[j][1] - y)), j) for j in cand)
                return (dd[0][1], 0.0) if dd[1][0] >= dd[0][0] + 6 else (dd[0][1], 1e9)
            # a blob with no hole's middle in it (the solder on the end of the track stands apart
            # from the pad's own by a dark line): the nearest hole, by distance, below
        d = np.hypot(hx[:, 0] - x, hx[:, 1] - y)
        d[hidden] = 1e9
        if len(leg_ids):
            d[leg_ids] = 1e9
        if i is not None:
            d[i] = 1e9
        j = int(np.argmin(d))
        dj = float(d[j])
        d[j] = 1e9
        if float(d.min()) < dj + 6:
            # between two holes: the pins of a chip are 27 pixels apart, and an end 13 pixels
            # from one is 14 from the next. Seen at U34: walks from U40-14 ended "on" pin 6
            # and on pin 7. Such an end names no hole.
            return j, 1e9
        return j, dj

    def pale_track(xi, yi):
        """Is the "solder" under a walk at (xi, yi) only a pale stretch of track? A track can be
        so pale for a few pixels that it counts as solder (seen below U52 pin 4, next to a via:
        the walk took it for the via's solder, looked straight on and jumped 17 pixels over a
        bend onto the via's own track). Real solder is a blob with a hole in it, or a big one
        (a leg, a part's wire); a blob under 40 pixels with no hole in it is pale track."""
        w = slab[yi - 1:yi + 2, xi - 1:xi + 2].ravel()
        w = w[w > 0]
        if not len(w):
            return False
        b_ = int(np.bincount(w).argmax())
        return b_ not in holes_of_blob and blob_area[b_] < 40

    def leaves(i):
        """The points where tracks leave hole i.
        A chip pin on the component side (legs): see above. Any other hole: in each of 72
        directions the hole's own solder is followed outward to where it stops (the end of a
        track at a hole is covered with solder, as far as 14 pixels out: seen at U1 pin 11), and
        2 pixels beyond that the point must be green and stand out 8 steps or more above the
        points 3 pixels to both sides (12 missed the dim track at U1 pin 8; a wrong start costs
        little, the walk and the walk back are the test). The strongest direction of each such group is a leaving
        point. (A fixed circle of 12 pixels was used first: it missed U1 pin 11, where the
        circle lay on solder, and U1 pin 8, where the track is dim that near the pad.)"""
        cx, cy = hx[i]
        vals, pts = [], []
        for a_ in range(72):
            a = math.radians(a_ * 5)
            ca, sa = math.cos(a), math.sin(a)
            if i in legs:
                R = 14.0
            else:
                R = 8.0
                for r in range(5, 19):
                    xi, yi = int(round(cx + r * ca)), int(round(cy + r * sa))
                    if 0 <= xi < w_ and 0 <= yi < h_ and silver[yi, xi] and (blob_of[i] == 0 or slab[yi, xi] == blob_of[i]):
                        R = r + 3.0
            x, y = cx + R * ca, cy + R * sa
            xi, yi = int(round(x)), int(round(y))
            ok = 3 <= xi < w_ - 3 and 3 <= yi < h_ - 3 and green[yi, xi] and not silver[yi, xi]
            vals.append(at(x, y) - max(at(x - 3 * sa, y + 3 * ca), at(x + 3 * sa, y - 3 * ca)) if ok else -99)
            pts.append((x, y))
        found = []
        for a_ in range(72):
            c = vals[a_]
            if c < 8 or c < vals[a_ - 1] or c <= vals[(a_ + 1) % 72]:
                continue
            a = math.radians(a_ * 5)
            if names[i] in skip and skip[names[i]](math.cos(a), math.sin(a)):
                continue
            if i in legs:
                # the pad's own track leaves in the pin's column (see the note on columns above):
                # outward, and no more than 5 pixels to the side
                if math.cos(a) * legs[i][0] + math.sin(a) * legs[i][1] <= 0:
                    continue
                if abs((pts[a_][0] - cx) * -legs[i][1] + (pts[a_][1] - cy) * legs[i][0]) > 5:
                    continue
            found.append(pts[a_])
        return found
    def walk(i, sx, sy, ang, most=6000, trail=None):
        """Walk from (sx, sy) in direction ang. i = the hole that does not count as the end
        (None: every hole counts). trail, when given, gets (x, y, direction) of every step."""
        x, y = sx, sy
        lost = 0
        good = None                              # the last point on the track: (x, y, direction)
        heads = []                               # the direction at every step, for the turn-back test
        for step in range(most):
            boxed = False
            for bx0, by0, bx1, by1 in straight:
                if bx0 <= x <= bx1 and by0 <= y <= by1:
                    boxed = True
            if boxed:
                # tracks run in eight directions: the direction is set to the nearest of them, so
                # a walk that came in a degree or two off does not slide onto the next track
                ang = round(ang / (math.pi / 4)) * (math.pi / 4)
                x, y = x + math.cos(ang), y + math.sin(ang)
                if trail is not None:
                    trail.append((x, y, ang))
                xi, yi = int(round(x)), int(round(y))
                if silver[yi - 1:yi + 2, xi - 1:xi + 2].sum() >= 5:
                    j, d = nearest_other(x, y, i)
                    return (j if d <= 18 else None), step, "solder", (x, y)
                lost, good = 0, (x, y, ang)
                continue
            # A track never turns right round within 24 pixels (it runs in eight directions and
            # bends 45 degrees at a time). A walk that has turned more than 100 degrees in 24
            # steps is following something else: seen in the ink stamp, where a walk swung round
            # along a stroke in 20 steps and came back on the next track.
            heads.append(ang)
            if len(heads) > 24 and abs(heads[-1] - heads[-25]) > math.radians(100):
                return None, step, "turned back", (x, y)
            best = None
            for da in (0, -22.5, 22.5, -45, 45):
                a = ang + math.radians(da)
                dx, dy = math.cos(a), math.sin(a)
                v = (at(x + dx, y + dy) + at(x + 2 * dx, y + 2 * dy) + at(x + 3 * dx, y + 3 * dy) + at(x + 4 * dx, y + 4 * dy)) / 4 - abs(da) * 0.08
                if best is None or v > best[0]:
                    best = (v, a)
            ang = 0.6 * ang + 0.4 * best[1] if abs(best[1] - ang) < 1 else best[1]
            dx, dy = math.cos(ang), math.sin(ang)
            x, y = x + dx, y + dy
            c = max((-0.7, 0.0, 0.7), key=lambda o: at(x - o * dy, y + o * dx))   # onto the middle of the track
            x, y = x - c * dy, y + c * dx
            xi, yi = int(round(x)), int(round(y))
            if not (5 <= xi < w_ - 5 and 5 <= yi < h_ - 5):
                return None, step, "ran off the photo", (x, y)
            if trail is not None:
                trail.append((x, y, ang))
            if (step > 6 or i is None) and silver[yi - 1:yi + 2, xi - 1:xi + 2].sum() >= 5 and not pale_track(xi, yi):
                # Solder under the walk. Does the track END here, or only pass a solder point
                # that bulges over it (a track runs 2 to 3 pixels from a pad's edge)? Straight on
                # in the direction of the last good point, 6 to 24 pixels ahead: when the track
                # is there for 4 pixels in a row (copper, a ridge, no solder) it passes, and the
                # walk goes on from there. If the track did end on this hole and another leaves
                # it straight opposite, going on is right too: the hole joins the two.
                # Seen at the Z80: the track from pin 35 runs along above the pin row and
                # "ended" on pin 26.
                if good is not None:
                    ga = good[2]
                    cx_, cy_ = math.cos(ga), math.sin(ga)
                    run = 0
                    passed = None
                    for t in range(6, 25):
                        px_, py_ = x + t * cx_, y + t * cy_
                        qi, qj = int(round(px_)), int(round(py_))
                        if not (5 <= qi < w_ - 5 and 5 <= qj < h_ - 5):
                            break
                        on = (silver[qj - 1:qj + 2, qi - 1:qi + 2].sum() < 3 and g[qj, qi] >= level[qj, qi]
                              and ridge(px_, py_, cx_, cy_) >= 8)
                        if not on and g[qj, qi] < level[qj, qi] and not silver[qj, qi]:
                            break                # bare board in between: what lies beyond is another track
                        run = run + 1 if on else 0
                        if run >= 4:
                            passed = (px_, py_)
                            break
                    if passed is not None:
                        x, y, ang, lost = passed[0], passed[1], ga, 0
                        good = (x, y, ang)
                        continue
                # component side: the solder met may be the top of a chip pin's pad, 10 pixels
                # from the middle of its hole. In the pin's column, heading for the chip: that pin.
                j = on_leg(x, y, dx, dy, i)
                if j is not None:
                    return j, step, "chip pin", (x, y)
                j, d = nearest_other(x, y, i)
                return (j if d <= 18 else None), step, "solder", (x, y)
            # Off the track: darker than the copper level. (Also asking for a ridge under every
            # step was tried against the ink stamp: it lost the walks at sharp corners, where a
            # walk cuts the corner for a few steps. U10 pin 1 to pin 4 is the test for that.)
            lost = lost + 1 if (g[yi, xi] < level[yi, xi] or (flat[yi, xi] and ridge(x, y, dx, dy) < 12)) else 0
            if lost == 0:
                good = (x, y, ang)
            elif good is not None:
                # In the dark nothing steers: go straight on from the last good point. (Left to
                # steer, a walk turned along a stroke of the ink stamp onto the next track and
                # came back on it: U47 pin 37 "ended" on pin 38.)
                x, y, ang = good[0] + lost * math.cos(good[2]), good[1] + lost * math.sin(good[2]), good[2]
            if lost >= 5 and good is not None:
                # Something dark lies across the track (an inspector's ink stamp crosses twenty
                # tracks on the solder side below U32). The track is taken to go on when, straight
                # on in the direction it had, within 20 pixels of the last good point, it is there
                # again for 3 pixels in a row: on the copper, and standing out as a ridge.
                gx, gy, ga = good
                cx_, cy_ = math.cos(ga), math.sin(ga)
                for t in range(6, 21):
                    again = True
                    for t2 in (t, t + 1, t + 2):
                        px_, py_ = gx + t2 * cx_, gy + t2 * cy_
                        qi, qj = int(round(px_)), int(round(py_))
                        if not (5 <= qi < w_ - 5 and 5 <= qj < h_ - 5) or g[qj, qi] < level[qj, qi] or ridge(px_, py_, cx_, cy_) < 12:
                            again = False
                            break
                    if again:
                        x, y, ang, lost = gx + t * cx_, gy + t * cy_, ga, 0
                        good = None                  # one crossing at a time: no second jump from the same point
                        break
            if lost >= 5:
                j = on_leg(x, y, dx, dy, i)
                if j is not None:
                    return j, step, "chip pin", (x, y)
                return None, step, "lost the track", (x, y)
        return None, most, "too long", (x, y)

    # The start of a walk is checked by walking BACK: from the point 12 steps out (half way,
    # on a shorter walk), turned round, the track must lead to the solder of the hole the walk
    # started from within 40 steps. When the start was a jump onto a track that only passes the
    # hole (2 to 3 pixels from its solder, or from the tip of a bent-over chip leg), the walk
    # back runs on along that track past the hole, and the walk is marked "start not confirmed".
    # Seen at memory chip U50: the track from pad 4 runs up between pads 5 and 6, 3 pixels from
    # the leg tip of pad 5.
    def same_chip(i, j):
        return "-" in names[i] and "-" in names[j] and names[i].split("-")[0] == names[j].split("-")[0]

    def short_links(i):
        """Holes joined to hole i by a stub too short to walk: [(hole, length, (x, y))].
        Seen on the component side at U5 pin 10: a hole 17 pixels above the pin, the track
        between the two solder blobs 6 pixels long. In each of 72 directions: the hole's own
        solder, then 2 to 12 pixels of green copper with no dark pixel, standing out 8 steps
        above the points 3 pixels to both sides at its middle, then the solder of another
        hole, all within 20 pixels of the middle of hole i."""
        cx, cy = hx[i]
        got = {}
        # Two holes in ONE blob of solder, no more than 24 pixels apart: the stub between them
        # is covered with solder (seen at U5 pin 10 and the hole above it). Not two pins of one
        # chip: those run together by their bent-over legs, which join nothing.
        for j in holes_of_blob.get(blob_of[i], []):
            if j == i or same_chip(i, j):
                continue
            if math.hypot(hx[j][0] - cx, hx[j][1] - cy) <= 24:
                got[j] = (0, (hx[j][0], hx[j][1]))
        for a_ in range(72):
            a = math.radians(a_ * 5)
            ca, sa = math.cos(a), math.sin(a)
            own_end = None
            stretch = []
            grey_seen = False
            for r in range(4, 21):
                x, y = cx + r * ca, cy + r * sa
                xi, yi = int(round(x)), int(round(y))
                if not (3 <= xi < w_ - 3 and 3 <= yi < h_ - 3):
                    break
                if silver[yi, xi]:
                    if blob_of[i] and slab[yi, xi] == blob_of[i]:
                        own_end, stretch, grey_seen = r, [], False
                        continue
                    if own_end is None or not (2 <= len(stretch) <= 12):
                        break
                    mx, my = stretch[len(stretch) // 2]
                    if not grey_seen and at(mx, my) - max(at(mx - 3 * sa, my + 3 * ca), at(mx + 3 * sa, my - 3 * ca)) < 8:
                        break
                    j, d = nearest_other(x, y, i)
                    if d > 18 or j in got or same_chip(i, j):
                        break
                    if grey_seen:
                        # Dull solder counts only on the component side, between a chip pin and a
                        # hole in that pin's column. Allowed everywhere it doubled the nets with
                        # two neighbouring pins of one chip on them (18 to 36): on the solder
                        # side the bent-over legs are dull grey too, and lead to the next hole.
                        pin_, other_ = (i, j) if i in legs else (j, i)
                        if pin_ not in legs:
                            break
                        ox, oy = legs[pin_]
                        if abs((hx[other_][0] - hx[pin_][0]) * -oy + (hx[other_][1] - hx[pin_][1]) * ox) > 5:
                            break
                    got[j] = (len(stretch), (x, y))
                    break
                if own_end is None:
                    continue
                # the stub is green copper, or dull solder: grey (no colour) and not black. The
                # board is green and a shadow is black, so grey between two blobs of solder is
                # metal (measured at U5 pin 10: 6 pixels with saturation about 40, value 72 to 115)
                grey = dull[yi, xi]
                if not grey and (not green[yi, xi] or g[yi, xi] < level[yi, xi]):
                    break
                grey_seen = grey_seen or grey
                stretch.append((x, y))
        # Two holes that are not pads of a part (two vias) with less than 4 pixels between their
        # solder are NOT joined: side by side their rims run together in the photo. Seen between
        # U16 and U25: the via of U25 pin 13 (address A1) and the via of U16 pin 6 (address A6),
        # 18 pixels apart, were joined by a "stub" 2 pixels long.
        return [(j, n, end) for j, (n, end) in got.items()
                if n >= 4 or not (names[i].startswith("H") and names[j].startswith("H"))]

    out = []
    for i in (range(len(names)) if only is None else only):      # only: walk from these holes alone
        if hidden[i]:
            continue
        for j, n, end in short_links(i):
            out.append((i, j, n, "short link", end))
            if paths is not None:
                paths.append([(hx[i][0], hx[i][1], 0.0), (end[0], end[1], 0.0)])
        for sx, sy in leaves(i):
            trail = []
            j, n, why, end = walk(i, sx, sy, math.atan2(sy - hx[i][1], sx - hx[i][0]), trail=trail)
            if j is not None and trail:
                bx, by, bang = trail[min(12, len(trail) // 2)]
                bj, _bn, bwhy, _bend = walk(None, bx, by, bang + math.pi, most=40)
                if bwhy not in ("solder", "chip pin") or bj != i:
                    why = "start not confirmed"
            out.append((i, j, n, why, end))
            if paths is not None:                # for drawing: every step of every walk
                paths.append(trail)
    if lanes is not None and legs:
        # Component side: the tracks that go in under a chip BETWEEN two of its pins. Many of
        # them have no hole at either end in sight (a line that runs under a whole column of
        # chips), so no walk from a hole finds them. Each chip row is searched for them: along a
        # line 12 pixels out from the row, between every two neighbouring pins, from 5 pixels
        # past one pin's column to 5 short of the next (a pad's own track lies in its column).
        # A point there that is green copper and stands out 8 steps above the points 3 pixels to
        # both sides, strongest of its neighbours, is a track: it is walked away from the chip.
        # lanes gets (pin a, pin b, x, y, end hole or None, length, how it ended, where).
        rows_of = {}
        for i_ in legs:
            rows_of.setdefault((names[i_].split("-")[0], round(legs[i_][0]), round(legs[i_][1])), []).append(i_)
        for (_ref, _ox, _oy), row_ in sorted(rows_of.items()):
            row_.sort(key=lambda i_: hx[i_][0] * abs(legs[i_][1]) + hx[i_][1] * abs(legs[i_][0]))
            for ia, ib in zip(row_, row_[1:]):
                if only is not None and ia not in only and ib not in only:
                    continue
                ox, oy = legs[ia]
                d_ = float(np.hypot(hx[ib][0] - hx[ia][0], hx[ib][1] - hx[ia][1]))
                if d_ > 40:
                    continue
                rx, ry = (hx[ib][0] - hx[ia][0]) / d_, (hx[ib][1] - hx[ia][1]) / d_
                vals, pts = [], []
                t_ = 5.0
                while t_ <= d_ - 5.0:
                    x, y = hx[ia][0] + rx * t_ + ox * 12, hx[ia][1] + ry * t_ + oy * 12
                    xi, yi = int(round(x)), int(round(y))
                    ok = 3 <= xi < w_ - 3 and 3 <= yi < h_ - 3 and green[yi, xi] and not silver[yi, xi]
                    vals.append(ridge(x, y, ox, oy) if ok else -99)
                    pts.append((x, y))
                    t_ += 1.0
                for n_ in range(len(vals)):
                    c = vals[n_]
                    if c < 8 or (n_ > 0 and c < vals[n_ - 1]) or (n_ + 1 < len(vals) and c <= vals[n_ + 1]):
                        continue
                    trail = []
                    j, n, why, end = walk(None, pts[n_][0], pts[n_][1], math.atan2(oy, ox), trail=trail)
                    lanes.append((ia, ib, pts[n_][0], pts[n_][1], j, n, why, end))
                    if paths is not None:
                        paths.append(trail)
    return out


def cmd_supply(a):
    """Write the two supply lines of inferred.txt: every chip's +5 V pin, every chip's ground pin."""
    chips = read_chips()
    parts, _points = read_board()
    pins = {"+5V": [], "GND": []}
    for c in parts:
        for n, (name, kind) in sorted(chips.get(c["type"].strip("?()"), {}).items(), key=lambda t: int(t[0])):
            if kind == "power_in":
                key = rail_name(name)
                if key is None:
                    sys.exit("supply pin with a name not known: %s %s" % (c["ref"], name))
                pins[key].append("%s-%s" % (c["ref"], n))
    path = os.path.join(HERE, "inferred.txt")
    keep = [l for l in open(path, encoding="utf-8").read().split("\n") if not re.match(r"(\+5V|GND)\s*\|", l)]
    while keep and not keep[-1]:
        keep.pop()
    keep += ["+5V | %s | B2 |" % " ".join(pins["+5V"]), "GND | %s | B2 |" % " ".join(pins["GND"])]
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(keep) + "\n")
    print("+5V pins:", len(pins["+5V"]), " GND pins:", len(pins["GND"]))


NOTHING = (0, 0, frozenset(), frozenset())   # what is known about a net with no pins on it


def possible(f):
    outs, drivers, sigs, fam = f
    if outs > 1 or len(sigs) > 1:
        return False
    if outs and drivers > outs:              # a plain output on a net with a three-state or two-way pin
        return False
    if len({group for group, _member in fam}) < len(fam):
        return False
    return not (drivers and sigs and next(iter(sigs)) in ("GND", "+5V"))

def add(f1, f2):
    return f1[0] + f2[0], f1[1] + f2[1], f1[2] | f2[2], f1[3] | f2[3]


def total_of(roots, sg, sabout, about):
    """What is known about the traced nets `roots` taken together, each with every other net
    that inferred.txt puts on the same signal (sg, sabout: see cmd_build)."""
    seen, total = set(), NOTHING
    for r in roots:
        s_ = sg.find(r)
        if s_ not in seen:
            seen.add(s_)
            total = add(total, sabout.get(s_, about[r]))
    return total


def under_chip(holes, parts, g, about, named, top_lanes, index_by_name, sg, sabout):
    """The joins under chips, from the tracks found between two pins of a chip row (component side).
    Writes out/under-chip-joins.txt and adds to out/hidden-under-chips.txt. Called by build; 'under'
    runs it again alone from the state the last build saved."""
    # Tracks that the walker followed to where they go in under a chip, between two pins
    # (component side). A chip with its rows 0.3 inch apart leaves no room under it to turn, so a
    # track that goes in between pins k and k+1 of one row comes out between the same two pins
    # of the other row; with two tracks side by side, in the same left to right order. That is
    # INFERRED, not seen. Such a pair is NOT joined in nets-draft.txt: it is written to
    # under-chip-joins.txt in the layout of inferred.txt, so the drawing marks it "inferred"
    # and it lands on the list for the multimeter. Nothing is paired when the two rows show a
    # different number of tracks, when a hole lies under the chip in that gap (the track may end
    # on it), under a wide chip (room to turn: seen under EPROM socket U53), or when the joined
    # net would break a pin rule.
    # Each track found between two pins of a chip row (top_lanes) is one end of a hidden
    # stretch. What it is joined to:
    #   - the hole its walk away from the chip ended on (seen);
    #   - the track of another chip row where that walk ended, when it ran from under one chip
    #     to under the next (seen);
    #   - the track between the same two pins on the other row of its own chip (INFERRED, by
    #     the rule above).
    pins_n = {c["ref"]: c["pins"] for c in parts}
    wide_ = {c["ref"]: c["wide"] for c in parts}

    def slot_of(ia, ib):
        ref_ = holes[ia][0].split("-")[0]
        p = min(int(holes[ia][0].split("-")[1]), int(holes[ib][0].split("-")[1]))
        half = pins_n[ref_] // 2
        return (ref_, p, "lo") if p < half else (ref_, pins_n[ref_] - p, "up")

    lane_slot = [slot_of(ia, ib) for ia, ib, *_r in top_lanes]
    lg = Groups(len(holes) + len(top_lanes))     # holes first, then the tracks between pins
    seen_links = 0
    for n_, (ia, ib, x, y, j, steps, why, end) in enumerate(top_lanes):
        if j is not None and why in ("solder", "chip pin"):
            lg.join(len(holes) + n_, j)
            seen_links += 1
        elif why in ("solder", "lost the track") and steps >= 10:
            # ended at another chip row? then on the track found there: within 4 pixels of it
            # across, and no more than 20 from its starting point
            for m_, (_a, _b, x2, y2, *_r2) in enumerate(top_lanes):
                if m_ != n_ and abs(end[0] - x2) <= 4 and abs(end[1] - y2) <= 20:
                    lg.join(len(holes) + n_, len(holes) + m_)
                    seen_links += 1
                    break
    by_slot = {}
    for n_, (ref_, k, row_) in enumerate(lane_slot):
        by_slot.setdefault((ref_, k), {"lo": [], "up": []})[row_].append((top_lanes[n_][2], n_))
    hidden_holes = [h[1] for h in holes if h[3] != "pad"]
    under_lines, n_pairs = [], 0
    for (ref_, k), e in sorted(by_slot.items(), key=lambda t: (pin_key(t[0][0] + "-1"), t[0][1])):
        slot = "%s between pins %d/%d and %d/%d" % (ref_, k, k + 1, pins_n[ref_] + 1 - k, pins_n[ref_] - k)
        lo_, up_ = sorted(e["lo"]), sorted(e["up"])
        count = "tracks going in, below: %d, above: %d" % (len(lo_), len(up_))
        pa = holes[index_by_name["%s-%d" % (ref_, k)]][1]
        pb = holes[index_by_name["%s-%d" % (ref_, k + 1)]][1]
        pu = holes[index_by_name["%s-%d" % (ref_, pins_n[ref_] + 1 - k)]][1]
        if wide_[ref_]:
            under_lines.append("walked, NOT PAIRED under %s: a wide chip, room to turn; %s" % (slot, count))
        elif [1 for vx, vy in hidden_holes if pa[0] - 2 < vx < pb[0] + 2 and pu[1] + 8 < vy < pa[1] - 8]:
            under_lines.append("walked, NOT PAIRED under %s: a hole lies under the chip in this gap; %s" % (slot, count))
        elif len(lo_) != len(up_):
            under_lines.append("walked, NOT PAIRED under %s: %s" % (slot, count))
        else:
            for (_xa, na), (_xb, nb) in zip(lo_, up_):
                lg.join(len(holes) + na, len(holes) + nb)
                n_pairs += 1
            under_lines.append("walked, paired under %s: %s" % (slot, count))
    # All holes of one traced net are one group here too. Without this a net whose holes were
    # reached by two different under-chip tracks came out in two groups, each judged alone
    # (seen: U6-1/U43-1 once with display chip output MA0 and once with latch output U8-9; each
    # possible alone, the three together an output on an output).
    for i in range(len(holes)):
        lg.join(i, g.find(i))
    pins_of_root = {g.find(mem[0]): pins for pins, _v, mem in named}
    clusters = {}                                # joined group -> the traced nets in it
    for i in range(len(holes)):
        r = g.find(i)
        if r in pins_of_root:
            c_ = clusters.setdefault(lg.find(i), [])
            if r not in c_:
                c_.append(r)
    n_under = 0
    accepted = []                                # the groups of traced nets taken to be one
    refused_roots = set()                        # nets of a group that was dropped
    with open(os.path.join(HERE, "out", "under-chip-joins.txt"), "w", newline="\n") as f:
        f.write("# Machine output of pcbtrace.py, NOT CHECKED. Nets taken to be one because a track goes in under a\n"
                "# chip between two pins on one row and a track comes out between the same two pins on the other\n"
                "# row. INFERRED, not seen. Layout as inferred.txt: name | pins | reason | multimeter test.\n"
                "# The pins of the biggest traced net come first; hidden-under-chips.txt names each pair.\n")
        for roots in sorted(clusters.values(), key=lambda rs: pin_key(pins_of_root[rs[0]][0])):
            if len(roots) < 2:
                continue
            total = total_of(roots, sg, sabout, about)
            roots.sort(key=lambda r: -len(pins_of_root[r]))
            line = " ".join(p for r in roots for p in pins_of_root[r])
            if not possible(total):
                under_lines.append("walked, REFUSED: the nets joined under chips would break a pin rule: " + line)
                refused_roots.update(roots)
                continue
            n_under += 1
            accepted.append(list(roots))
            f.write("UNDER%03d | %s | B5 |\n" % (n_under, line))
    # A track that goes in under a chip on one row, where nothing comes out between the same two
    # pins on the other row, ends under the chip: on one of the four pins beside its gap (the
    # two it passes between, and the two opposite). Listed with what is known about each of the
    # four, for the work on inferred.txt.
    # When three of the four cannot be (the pin rules forbid them) the fourth is taken, as
    # INFERRED, reason B8 in inferred.txt. Not when the track's net is part of a group that was
    # dropped above, and a net or pin is used for one such join only.
    ends_taken = []
    used_roots = {r for rs in accepted for r in rs}
    for (ref_, k), e in sorted(by_slot.items(), key=lambda t: (pin_key(t[0][0] + "-1"), t[0][1])):
        if wide_[ref_] or len(e["lo"]) + len(e["up"]) != 1:
            continue
        pa = holes[index_by_name["%s-%d" % (ref_, k)]][1]
        pb = holes[index_by_name["%s-%d" % (ref_, k + 1)]][1]
        pu = holes[index_by_name["%s-%d" % (ref_, pins_n[ref_] + 1 - k)]][1]
        if [1 for vx, vy in hidden_holes if pa[0] - 2 < vx < pb[0] + 2 and pu[1] + 8 < vy < pa[1] - 8]:
            continue
        n_ = (e["lo"] + e["up"])[0][1]
        roots = clusters.get(lg.find(len(holes) + n_), [])
        if not roots:
            continue
        words, can, on_net = [], [], False
        for q in (k, k + 1, pins_n[ref_] + 1 - k, pins_n[ref_] - k):
            name = "%s-%d" % (ref_, q)
            rc = g.find(index_by_name[name])
            if rc in roots:
                words.append(name + " (is on this net)")
                on_net = True
            elif not possible(total_of(list(roots) + [rc], sg, sabout, about)):
                words.append(name + " (cannot be)")
            else:
                words.append(name + (" (free)" if len(pins_of_root.get(rc, [name])) == 1 else " (has a net)"))
                can.append(rc)
        took = ""
        if len(can) == 1 and not on_net and not (set(roots) & refused_roots) and can[0] not in used_roots \
                and not (set(roots) & used_roots and [1 for rs in ends_taken if set(rs) & set(roots)]):
            ends_taken.append(list(roots) + can)
            used_roots.update(roots)
            used_roots.add(can[0])
            took = "  TAKEN: the only one that can be"
        under_lines.append("ENDS under %s, going in on the %s row, from %s: %s%s" % (
            ref_, "lower" if e["lo"] else "upper", " ".join(p for r in roots for p in pins_of_root[r][:6]), "; ".join(words), took))
    with open(os.path.join(HERE, "out", "under-chip-joins.txt"), "a", newline="\n") as f:
        for rs in ends_taken:
            n_under += 1
            accepted.append(rs)
            f.write("UNDER%03d | %s | B8 |\n" % (n_under, " ".join(p for r in rs for p in pins_of_root.get(r, [holes[r][0]]))))
    with open(os.path.join(HERE, "out", "under-chip-walked.txt"), "w", newline="\n") as f:
        f.write("# Machine output of pcbtrace.py, NOT CHECKED. The tracks found between two pins of a chip row\n"
                "# (component side) and walked away from the chip: what was paired, what was not, and where a\n"
                "# track that does not come out again can end.\n")
        for line in under_lines:
            f.write(line + "\n")
    print("tracks found between pins of a chip row:", len(top_lanes), " seen to end on a hole or on another such track:", seen_links,
          " paired under a chip:", n_pairs, " nets joined under chips (inferred):", n_under, " of them by ruling out three pins of four:", len(ends_taken))
    return accepted


def cmd_under(a):
    import pickle
    under_chip(*pickle.load(open(os.path.join(a.work, "under-state.pkl"), "rb")))


def cmd_build(a):
    """Join pads into nets from the copper on both sides. Writes nets.txt and work pictures."""
    m, bp, _tp = load_map(a.work)
    pitch = json.load(open(os.path.join(a.work, "rows.json")))["pitch"]
    top = load(a.photos, TOP)
    bot = load(a.photos, BOT, mirror=True)
    p = m(bp)                                    # solder blobs in component photo pixels
    parts, points = read_board()
    pads = place_pads(parts, p, pitch)
    blob_name = {j: n for n, _xy, j in pads if j >= 0}
    # pads of the other parts: each takes the nearest solder point that has no name yet
    pin_name = {}
    for name, x, y in points:
        d = (p[:, 0] - x) ** 2 + (p[:, 1] - y) ** 2
        for j in np.argsort(d)[:4]:
            if d[j] < 11 * 11 and int(j) not in blob_name and int(j) not in pin_name:
                pin_name[int(j)] = name
                break
        else:
            print("board.txt: no free solder point near", name, int(x), int(y))
    missing = [(n, xy) for n, xy, j in pads if j < 0]
    print("chip pads", len(pads), "of which no solder blob found:", len(missing))

    # inverse map for pads whose blob was not found: nearest found blobs give the local shift
    def to_bot(xy):
        d = (p[:, 0] - xy[0]) ** 2 + (p[:, 1] - xy[1]) ** 2
        near = np.argsort(d)[:6]
        A = np.hstack([p[near], np.ones((len(near), 1))])
        sol = np.linalg.lstsq(A, bp[near, :2], rcond=None)[0]
        return np.array([xy[0], xy[1], 1.0]) @ sol

    # every hole: (name, top xy, bot xy, kind)
    holes = []
    th, tw = top.shape[:2]
    for j in range(len(bp)):
        x, y = p[j]
        if j in blob_name:
            holes.append([blob_name[j], (x, y), tuple(bp[j, :2]), "pad"])
            continue
        if j in pin_name:
            holes.append([pin_name[j], (x, y), tuple(bp[j, :2]), "pin"])
            continue
        xi, yi = int(round(x)), int(round(y))
        if not (5 <= xi < tw - 5 and 5 <= yi < th - 5):
            continue
        seen = True      # every solder blob on the solder side is taken as a hole through the board
        holes.append(["H%d" % j, (x, y), tuple(bp[j, :2]), "via" if seen else "hidden"])
    for n, xy in missing:
        holes.append([n, xy, tuple(to_bot(xy)), "pad"])

    bot_wide = wide_copper(bot)                 # the supply rails of the solder side: the same in every run

    eye_tracks = read_tracks()
    index_by_name = {h[0]: i for i, h in enumerate(holes)}
    copper_runs = {}                             # track reading -> [runs that found copper at its point, runs]
    bare = read_bare()
    bot_at = {h[0]: h[2] for h in holes}
    pins_all = {c["ref"]: c["pins"] for c in parts}

    def trace_once():
        """One run of finding the copper and joining the holes, at the settings in force.
        Returns (the groups of holes, the copper group each hole touches, the two label pictures)."""
        # solder side: tracks and solder together are the copper
        bcop, _gr = copper_big(bot)
        # NOT SOLVED: the chip legs are bent over on the solder side. A leg shows as a bright strip
        # 2 to 3 pixels wide from the solder point, often as far as the track that passes the pin
        # row, and joins the pad to that track here. It lies on top of the board's coating and
        # joins nothing. Seen at U17 (pins 1 to 6 on one net). Dropping bright copper that is not
        # green and narrower than 5 pixels was tried: the end of a real track at a solder point
        # is covered with solder and looks the same, so the pads lost their tracks too
        # (192 pins traced where 384 were; with 3 pixels kept round the solder point 319, and
        # U17 still joined).
        bcopper = (bcop | bot_wide).astype(np.uint8)
        # Also tried against the bent legs: tracks only (green copper, no solder) and the
        # pointing test of the component side (track_ends) for every hole. Far fewer joins: 86
        # nets where 165 were, and the rails no longer held together.
        # Copper thinner than SLIVER pixels of the photo joins nothing: a track is 3 pixels wide.
        # Seen at the supply plug J1: a strip one pixel wide down the blurred left edge of the
        # pads joined the +5 V pad to the ground pad below it.
        if SLIVER:
            k_ = int(round(SLIVER * S))
            bcopper = cv2.morphologyEx(bcopper, cv2.MORPH_OPEN, np.ones((k_, k_), np.uint8))
        del bcop
        # By-eye readings "bare": this pad has no track on the solder side; what leaves it is the
        # bent-over leg. Its solder point is taken out of the copper, from 7.5 pixels of the photo
        # towards the chip's other pin row (the pad's edge is at 6.5, the nearest passing track
        # starts at about 8.5) to 9 pixels the other way, so the leg joins the pad to nothing.
        for name_ in sorted(bare):
            if bare[name_] == "bare-top":
                continue                             # applied where the component side is read
            ref_, n_ = name_.split("-")
            other = "%s-%d" % (ref_, pins_all[ref_] + 1 - int(n_))
            if name_ not in bot_at or other not in bot_at:
                sys.exit("by-eye.txt: no such pin: " + name_)
            p0, p1 = np.array(bot_at[name_], float), np.array(bot_at[other], float)
            u = (p1 - p0) / np.linalg.norm(p1 - p0)          # towards the other row
            v = np.array([-u[1], u[0]])
            # one side only: from 3 pixels off the middle of the pad to 7.5, so the pad keeps
            # the track that leaves it on its other side
            a_, b_ = {"bare": (7.5, -9.0), "bare-in": (7.5, 3.0), "bare-out": (-3.0, -7.5)}[bare[name_]]
            quad = np.array([p0 + a_ * u + 9 * v, p0 + a_ * u - 9 * v, p0 + b_ * u - 9 * v, p0 + b_ * u + 9 * v])
            cv2.fillPoly(bcopper, [np.round(quad * S).astype(np.int32)], 0)
        n_, lab_, st_, _c = cv2.connectedComponentsWithStats(bcopper, connectivity=8)
        small = st_[:, cv2.CC_STAT_AREA] < 16 * S * S
        small[0] = False
        bcopper[small[lab_]] = 0
        del lab_
        _n, blab = cv2.connectedComponents(bcopper, connectivity=4)
        del bcopper


        # component side: tracks only; cut a band along each pin row (the legs and their glare
        # bridge neighbours), then give every pad a short up-down stub and every via a dot
        tcop, tgreen = copper_big(top)
        # white print and shiny chip legs are bright too: keep only green copper
        tcopper = (tcop & tgreen).astype(np.uint8)
        del tcop, tgreen
        # Throw away specks (green glints on solder, smaller than a 4 x 4 pixel square of the photo).
        n_, lab_, st_, _c = cv2.connectedComponentsWithStats(tcopper, connectivity=8)
        small = st_[:, cv2.CC_STAT_AREA] < 16 * S * S
        small[0] = False
        tcopper[small[lab_]] = 0
        del lab_
        # Nothing under a chip can be seen: blank the whole area between its two rows of pads (what
        # shows there is light thrown back by the legs, not copper), and a little past the rows.
        for c in parts:
            half = c["pins"] // 2
            y1 = c["y"] + (6 if c["wide"] else 3) * pitch
            cv2.rectangle(tcopper, (int(S * (c["x"] - 13)), int(S * (c["y"] - 6))),
                          (int(S * (c["x"] + (half - 1) * pitch + 13)), int(S * (y1 + 6))), 0, -1)
        _n, tlab = cv2.connectedComponents(tcopper, connectivity=4)

        # Where is each hole on the component photo, exactly? The position worked out from the solder
        # side can be 3 pixels off. A via shows as a round silver spot: take the middle of that spot.
        hsv = cv2.cvtColor(top, cv2.COLOR_BGR2HSV)
        silver = ((hsv[:, :, 1] < 70) & (hsv[:, :, 2] > 140)).astype(np.uint8)
        for h in holes:
            if h[3] == "via":
                x, y = int(round(h[1][0])), int(round(h[1][1]))
                win = silver[y - 9:y + 10, x - 9:x + 10]
                if win.shape == (19, 19) and win.sum() >= 25:
                    ys, xs = np.nonzero(win)
                    dx, dy = xs.mean() - 9, ys.mean() - 9
                    if abs(dx) <= 5 and abs(dy) <= 5:
                        h[1] = (h[1][0] + dx, h[1][1] + dy)

        # Which tracks end at each hole. The last 4 pixels of a track next to the solder do not show
        # as green copper, and a passing track can be as near as 11 pixels, so nearness alone cannot
        # tell the two apart. Direction can: a track that ends at the hole POINTS at its middle; a
        # track that passes it runs past at 10 pixels or more (see track_ends).
        # A chip leg also hides the first millimetre or two of a track on the outer side of its pad
        # (up on the top row of a chip, down on the bottom row). There a narrow column straight out
        # from the pad is searched as well (see in_column). The column is left out when a via sits
        # in it: a via 1.5 mm from a pad is NOT joined to it (seen under the Z80: the via below
        # pin 11, +5 V, carries a data line), and the track in the column is the via's.
        pins_of = {c["ref"]: c["pins"] for c in parts}
        via_xy = np.array([h[1] for h in holes if h[3] != "pad"])
        ends_at = []                                # per hole: the track groups that end at it
        for name, (x, y), _b, kind in holes:
            found = track_ends(tlab, x, y)
            if bare.get(name) == "bare-top":         # by-eye reading: no track ends on this pad here
                ends_at.append([])
                continue
            if kind == "pad":
                n_pins = pins_of[name.split("-")[0]]
                out = -1 if int(name.split("-")[1]) > n_pins // 2 else 1
                close = (np.abs(via_xy[:, 0] - x) < 10) & (out * (via_xy[:, 1] - y) > 0) & (out * (via_xy[:, 1] - y) < 34)
                if not close.any():
                    for L, _mx in in_column(tlab, x, y, out, 5, 4, tip=True):
                        if L not in found:
                            found.append(L)
            ends_at.append(found)

        # Tracks on the component side that run under a chip, in between two pins, and out the other
        # side. The chip hides that stretch. One or two tracks fit between two pins. The tracks that
        # go in between pins k and k+1 of one row are taken to come out between the same two pins of
        # the other row, in the same left to right order. That is INFERRED, not seen: every such join
        # is written to hidden-under-chips.txt. Where the number of tracks on the two sides differs,
        # at least one of them ends under the chip; those are written there as LOST.
        pad_at = {}
        for name, xy, _j in pads:
            pad_at[name] = xy
        tunnels, lost, under_via = [], [], []
        under_idx = [i for i, h in enumerate(holes) if h[3] != "pad"]
        for c in parts:
            half = c["pins"] // 2
            for k in range(1, half):
                lo_a, lo_b = pad_at["%s-%d" % (c["ref"], k)], pad_at["%s-%d" % (c["ref"], k + 1)]
                up_a, up_b = pad_at["%s-%d" % (c["ref"], c["pins"] + 1 - k)], pad_at["%s-%d" % (c["ref"], c["pins"] - k)]
                below = in_column(tlab, (lo_a[0] + lo_b[0]) / 2, (lo_a[1] + lo_b[1]) / 2, 1, 8, 7.5)
                above = in_column(tlab, (up_a[0] + up_b[0]) / 2, (up_a[1] + up_b[1]) / 2, -1, 8, 7.5)
                slot = "%s between pins %d/%d and %d/%d" % (c["ref"], k, k + 1, c["pins"] + 1 - k, c["pins"] - k)
                # A via under the chip, in line with a track that goes in: the track cannot pass a
                # via without touching it (the via is as wide as the space between two pins), so it
                # is joined to the via. INFERRED: the chip hides it.
                lx, ux = (lo_a[0] + lo_b[0]) / 2, (up_a[0] + up_b[0]) / 2
                y_up, y_lo = (up_a[1] + up_b[1]) / 2, (lo_a[1] + lo_b[1]) / 2
                hit_via = False
                for side_tracks, sx in ((below, lx), (above, ux)):
                    for L, mid in side_tracks:
                        for vi in under_idx:
                            vx, vy = holes[vi][1]
                            if abs(vx - (sx + mid)) <= 5 and y_up + 8 < vy < y_lo - 8:
                                if L not in ends_at[vi]:
                                    ends_at[vi].append(L)
                                under_via.append((holes[vi][0], slot))
                                hit_via = True
                if hit_via:
                    continue
                # Under a WIDE chip (15 mm between its rows) there is room for a track to turn. Seen
                # at EPROM socket U53: the tracks from Z80 pins 13, 14 and 15 go in between pins
                # 18/17, 17/16 and 16/15 and must each end 1.5 pin steps to the left (at D7, D0 and
                # D1). So under a wide chip nothing is joined; the tracks are listed as lost.
                if c["wide"]:
                    if below or above:
                        lost.append((0, "below: %d, above: %d; a wide chip, not followed" % (len(below), len(above)), slot, ""))
                    continue
                if below and len(below) == len(above):
                    for (La, _xa), (Lb, _xb) in zip(below, above):
                        tunnels.append((La, Lb, slot))
                elif below or above:
                    lost.append((0, "below: %d, above: %d" % (len(below), len(above)), slot, ""))
        tmerge = Groups(int(tlab.max()) + 1)        # component side track groups joined by tunnels
        for a_, b_, _slot in tunnels:
            tmerge.join(a_, b_)
        for e in ends_at:                           # two tracks that end at one hole are one net
            for L in e[1:]:
                tmerge.join(e[0], L)
        os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
        with open(os.path.join(HERE, "out", "hidden-under-chips.txt"), "w", newline="\n") as f:
            f.write("# Machine output of pcbtrace.py, NOT CHECKED. Tracks on the component side that run under a chip.\n")
            for a_, b_, slot in tunnels:
                f.write("joined under %s\n" % slot)
            for vname, slot in under_via:
                f.write("joined to the via %s under %s\n" % (vname, slot))
            for L, where, slot, why in lost:
                f.write("LOST under %s: tracks going in, %s\n" % (slot, where))
        print("tracks joined under chips:", len(tunnels), " joined to a via under a chip:", len(under_via), " lost under chips:", len(lost))

        g = Groups(len(holes))
        touch = [[0, 0] for _h in holes]            # the copper group each hole touches: [top, bot]
        for side, lab, k in (("bot", blab, 2), ("top", tlab, 1)):
            first = {}
            for i, h in enumerate(holes):
                if side == "top" and h[3] == "hidden":
                    continue
                if side == "top":
                    L = tmerge.find(ends_at[i][0]) if ends_at[i] else 0

                else:
                    L = label_at(lab, h[k][0], h[k][1])
                if L == 0:
                    continue
                touch[i][0 if side == "top" else 1] = L
                if L in first:
                    g.join(first[L], i)
                else:
                    first[L] = i
            # by-eye readings "track": the track through this point ends on this pad
            for pin_, side_, x_, y_ in eye_tracks:
                if side_ != side:
                    continue
                if pin_ not in index_by_name:
                    sys.exit("by-eye.txt: no such pin: " + pin_)
                L = label_at(lab, x_, y_)
                if side == "top" and L:
                    L = tmerge.find(L)
                seen_runs = copper_runs.setdefault((pin_, side_, x_, y_), [0, 0])   # [runs with copper at the point, runs]
                seen_runs[1] += 1
                if L == 0:
                    continue
                seen_runs[0] += 1
                i = index_by_name[pin_]
                if L in first:
                    g.join(first[L], i)
                else:
                    first[L] = i
        return g, touch, tlab, blab, [list(e) for e in ends_at]

    # The copper is found three times: twice at looser settings (contrast evened out over the
    # board, which finds the faint tracks and also joins some neighbours) and last at the strict
    # settings. The strict run is the base. A join that only a looser run makes is taken when
    # the net it gives is POSSIBLE, judged by what the pins are (chips.txt, chips-by-hand.txt)
    # and by the named signals of inferred.txt:
    #   - at most one driving output on a net;
    #   - never two different named signals on one net (D0 with D4, +5 V with ground);
    #   - on a supply net no output, three-state or two-way pin;
    #   - never a plain output with a three-state or two-way pin (a bus line: the Z80's address
    #     and data pins, the outputs of a '244, '373 or '374, the data pins of a memory chip).
    #     A plain output always drives, so the two would fight whenever the bus pin drives;
    #   - never two numbered pins of one family of one chip on one net: two address pins of a
    #     memory chip, two data inputs of a register, two outputs of a buffer (A3 with A4, D0
    #     with D1). The three enable pins of a 74LS138 are left out of this: those are often
    #     tied together.
    # A join that fails is left out and counted.
    runs = []
    # PCB_ONLY_TIGHT=1 runs the tightest setting alone: 3 minutes, for looking at one place
    for over in ([] if os.environ.get('PCB_ONLY_TIGHT') else LOOSE_RUNS) + [{}]:
        saved = {k_: globals()[k_] for k_ in over}
        globals().update(over)
        g, touch, tlab, blab, ends_raw = trace_once()
        globals().update(saved)
        runs.append([g.find(i) for i in range(len(holes))])
    chips = read_chips()
    type_of = {c["ref"]: c["type"].strip("?()") for c in parts}
    signal_of = read_signals()
    g = Groups(len(holes))
    for i, r in enumerate(runs[-1]):
        g.join(r, i)
    # by-eye readings "join": pads followed by eye from end to end. Taken as they are; the
    # looser runs' joins are then judged with these in place, and "check" judges these too.
    # A hole that is no pad of a part has no lasting name (its H number is given anew whenever
    # the holes are found again), so a reading names it by where it is: top@X,Y, in pixels of
    # the component photo. It is the hole within 6 pixels of that point.
    def eye_hole(q_):
        if not q_.startswith("top@"):
            if q_ not in index_by_name:
                sys.exit("by-eye.txt: no such pin: " + q_)
            return index_by_name[q_]
        ex, ey = [float(v_) for v_ in q_[4:].split(",")]
        near = [(math.hypot(h[1][0] - ex, h[1][1] - ey), i) for i, h in enumerate(holes)]
        d_, i = min(near)
        if d_ > 6:
            sys.exit("by-eye.txt: no hole within 6 pixels of " + q_)
        return i

    for pins_ in read_joins():
        for q_ in pins_:
            g.join(eye_hole(pins_[0]), eye_hole(q_))

    # The supply. On the solder side two wide rails run across under each row of chips, in
    # between the two pin rows. A rail has a hole under the chip in the column of the chip's
    # supply pin; the short track from that hole to the pin is on the component side, hidden by
    # the chip. Seen at memory chip U49 (rail holes in the columns of pins 18 and 9) and counted
    # over the board: nearly every chip has a hole under it in the column of its ground pin.
    # A rail also has holes in other columns: there a pin of the chip is tied to +5 V or ground.
    # INFERRED, so done with care:
    #   - only a hole ON a rail counts: wide copper (wide_copper) runs on across from it, 10 to
    #     13 pixels to its left or right;
    #   - a "vote" is such a hole within 3 pixels (solder side) of the column of a supply pin of
    #     the chip it is under: it says that the rail at its height is that pin's rail;
    #   - a chip whose +5 V vote and ground vote lie at the same height (the two rails are 20
    #     pixels apart) does not vote: one of the two holes belongs to the other pin of its
    #     column. The same when a chip has two holes in the column of one supply pin;
    #   - two holes are on ONE rail when they lie within 4 pixels of the same height and wide
    #     copper runs between them over 85 % or more of the way (the rest is the dark rims of
    #     solder points). Height alone is not enough: the rows of chips are not all in line, and
    #     the +5 V rail of one chip can lie at the height of the ground rail of the next;
    #   - the rail a hole is on is what the votes on its rail say. If they differ, or there is
    #     none, the hole is left alone and listed as OPEN.
    # Then, for a hole on a known rail:
    #   - in the column of the chip's supply pin of that rail: joined to that pin;
    #   - in any other column: the hole belongs to one of the two pins of the column. When
    #     exactly one of them is an input, that pin is tied to the rail and joined; else OPEN.
    index_of = {h[0]: i for i, h in enumerate(holes)}

    def on_rail(i):
        bx, by = int(round(S * holes[i][2][0])), int(round(S * holes[i][2][1]))
        rows = slice(by - 2 * S, by + 2 * S + 1)
        return bool(bot_wide[rows, bx - 13 * S:bx - 10 * S].any() or bot_wide[rows, bx + 10 * S:bx + 13 * S + 1].any())

    under = []                                   # (hole, chip, [pins of its column]) for holes on a rail
    votes = []                                   # (hole, rail)
    for c in parts:
        table = chips.get(type_of[c["ref"]], {})
        n = c["pins"]
        px = [holes[index_of["%s-%d" % (c["ref"], k)]][2] for k in range(1, n + 1)]
        y0, y1 = min(p_[1] for p_ in px) + 12, max(p_[1] for p_ in px) - 12
        x0, x1 = min(p_[0] for p_ in px) - 5, max(p_[0] for p_ in px) + 5
        mine = []
        for i, h in enumerate(holes):
            if h[3] == "pad" or not (x0 <= h[2][0] <= x1 and y0 <= h[2][1] <= y1):
                continue
            # the column: the pin nearest across, and the pin opposite it in the other row
            k_near = min(range(1, n + 1), key=lambda k: abs(px[k - 1][0] - h[2][0]))
            col = sorted((k_near, n + 1 - k_near)) if abs(px[k_near - 1][0] - h[2][0]) <= 3 else []
            if on_rail(i):
                under.append((i, c["ref"], col))
            for k in col:                       # every hole under the chip takes part in the clash test below
                pname, kind = table.get(str(k), ("", ""))
                if kind == "power_in" and rail_name(pname):
                    mine.append((i, k, rail_name(pname)))
        clash = {i for i, k, rail in mine for j, k2, rail2 in mine
                 if (rail != rail2 and abs(holes[i][2][1] - holes[j][2][1]) <= 8) or (k == k2 and i != j)}
        votes += [(i, rail) for i, _k, rail in mine if i not in clash and on_rail(i)]
    line = Groups(len(holes))                    # holes on one rail
    for a_ in range(len(under)):
        ia = under[a_][0]
        xa, ya = holes[ia][2]
        for b_ in range(a_ + 1, len(under)):
            ib = under[b_][0]
            xb, yb = holes[ib][2]
            if abs(ya - yb) <= 4 and ia != ib:
                xl, xr = int(round(S * min(xa, xb))), int(round(S * max(xa, xb)))
                ym = int(round(S * (ya + yb) / 2))
                if xr > xl and bot_wide[ym - 2 * S:ym + 2 * S + 1, xl:xr].any(axis=0).mean() >= 0.85:
                    line.join(ia, ib)
    says = {}
    for i, rail in votes:
        says.setdefault(line.find(i), set()).add(rail)
    supply_notes, todo = [], []
    rail_at = {}                                 # hole -> the rail it is on
    joined_supply = tied = 0
    for i, ref, col in under:
        near = says.get(line.find(i), set())
        where = "the hole %s under %s, column of pins %s" % (holes[i][0], ref, "/".join(map(str, col)) or "none")
        if len(near) != 1:
            supply_notes.append("OPEN: %s: on a rail, and which rail is not known (%s)" % (where, "the votes differ" if near else "no vote on its rail"))
            continue
        rail = next(iter(near))
        rail_at[i] = rail
        table = chips.get(type_of[ref], {})
        own = [k for k in col if table.get(str(k), ("", ""))[1] == "power_in" and rail_name(table[str(k)][0]) == rail]
        inputs = [k for k in col if table.get(str(k), ("", ""))[1] == "input"]
        if own:
            supply_notes.append("supply, inferred: %s-%d joined to the hole %s on the %s rail" % (ref, own[0], holes[i][0], rail))
            todo.append((i, index_of["%s-%d" % (ref, own[0])]))
            joined_supply += 1
        elif len(inputs) == 1:
            supply_notes.append("tied, inferred: %s-%d (%s) joined to the hole %s on the %s rail; the other pin of the column is not an input" % (ref, inputs[0], table[str(inputs[0])][0], holes[i][0], rail))
            todo.append((i, index_of["%s-%d" % (ref, inputs[0])]))
            tied += 1
        else:
            supply_notes.append("OPEN: %s: on the %s rail; which pin is tied to it is not known" % (where, rail))
    for i, j in todo:
        g.join(i, j)
    with open(os.path.join(HERE, "out", "hidden-under-chips.txt"), "a", newline="\n") as f:
        f.write("\n".join(supply_notes) + "\n")
    print("supply pins joined to a rail hole under their chip:", joined_supply, " other pins tied to a rail:", tied, " open:", sum(1 for s_ in supply_notes if s_.startswith("OPEN")))

    NOTHING = (0, 0, frozenset(), frozenset())
    apart_of = read_by_eye()
    units = read_units()

    def facts(i):
        """(driving outputs, pins that can drive at all, named signals) of one hole."""
        name = holes[i][0]
        if holes[i][3] == "via":
            return (0, 0, frozenset([rail_at[i]]), frozenset()) if i in rail_at else NOTHING
        ref, n = name.split("-")
        pname, kind = chips.get(type_of.get(ref, ""), {}).get(n, ("", ""))
        sig = frozenset([signal_of[name]]) if name in signal_of else frozenset()
        fam = frozenset(pin_tags(name, chips.get(type_of.get(ref, ""), {}), units.get(type_of.get(ref, ""), {}), apart_of))
        if ref.startswith("RP"):
            # Two pins of one resistor pack are never on one net: a pack is a row of resistors,
            # each between two lines, or each from one line to a shared pin. (Without this the
            # looser copper runs put six of the eight pins of RP2 on one net, and with them
            # address A6 of memory chip U16 on address A2 of U25.)
            fam = fam | frozenset([((ref, "resistor pack"), name)])
        return int(kind == "output"), int(kind in ("output", "tri_state", "bidirectional")), sig, fam

    about = {}
    for i in range(len(holes)):
        r = g.find(i)
        about[r] = add(about.get(r, NOTHING), facts(i))
    # Both sides walked track by track (follow_tracks). A join is taken when a walk from one
    # hole ends on the solder of another, its start was confirmed by walking back, and the net
    # it gives is possible. Every walk is written to out/followed.txt.

    def no_track(kind, ux, uy):
        """bare: nothing leaves the pad; bare-in / bare-out: nothing on the side towards / away
        from the chip's other pin row (ux, uy points there)."""
        if kind == "bare":
            return lambda dx, dy: True
        if kind == "bare-in":
            return lambda dx, dy: dx * ux + dy * uy > 0
        return lambda dx, dy: dx * ux + dy * uy < 0

    skip = {}
    for name_ in bare:
        if bare[name_] == "bare-top":
            continue
        ref_, n_ = name_.split("-")
        p0 = np.array(bot_at[name_], float)
        p1 = np.array(bot_at["%s-%d" % (ref_, pins_all[ref_] + 1 - int(n_))], float)
        u_ = (p1 - p0) / np.linalg.norm(p1 - p0)
        skip[name_] = no_track(bare[name_], u_[0], u_[1])
    # Both photos are walked. On the component side the chips hide what is under them and the
    # white print cuts a track where it crosses one: a walk is lost there. The by-eye reading
    # "bare-top" (no track ends on this pad on the component side) is respected.
    skip_top = {name_: (lambda dx, dy: True) for name_ in bare if bare[name_] == "bare-top"}
    with open(os.path.join(HERE, "out", "followed.txt"), "w", newline="\n") as f:
        f.write("# Both sides walked track by track: side, from, to, length in pixels, how it ended, where\n"
                "# (top = component photo; bot = solder photo, mirrored).\n"
                "# both = a walk from the other end comes back; one = no walk comes back, the start was confirmed by walking back.\n")
        # the chip pins, with the direction away from the chip body, on the component photo
        legs_top = {}
        for i, h in enumerate(holes):
            if h[3] != "pad" or not h[0].startswith("U"):   # chips only: they have two pin rows
                continue
            ref_, n_ = h[0].split("-")
            other_ = "%s-%d" % (ref_, pins_all[ref_] + 1 - int(n_))
            if other_ not in index_by_name:
                continue
            v_ = np.array(h[1], float) - np.array(holes[index_by_name[other_]][1], float)
            legs_top[i] = tuple(v_ / np.linalg.norm(v_))
        for side_, photo_, k_, skip_, legs_ in (("bot", bot, 2, skip, None), ("top", top, 1, skip_top, legs_top)):
            lanes_ = []
            walks = follow_tracks(photo_, [h[k_] for h in holes], [h[0] for h in holes], skip_, legs_, straight=read_straight()[side_], lanes=lanes_)
            if side_ == "top":
                top_lanes = lanes_
            reached = {(i, j) for i, j, _n, why, _end in walks if j is not None and why in ("solder", "chip pin", "short link")}
            linked = {(i, j) for i, j, _n, why, _end in walks if why == "short link"}
            walked = walk_refused = 0
            # One track cannot end on two pads side by side. Where the walks join a hole X to
            # two neighbouring pins of one part, the pair confirmed from both ends is kept and
            # the one-way pair dropped; with both one-way, neither is taken. (Seen on the solder
            # side: a walk from U7 pin 11 crossed to the track of pin 12 beside it and reached
            # that track's hole, which put an inverter's input on the next inverter's output;
            # the same at U9 pins 9 and 10.)
            claims = {}
            for (i, j) in reached:
                for x_, p_ in ((i, j), (j, i)):
                    if holes[p_][3] == "pad" and "-" in holes[p_][0]:
                        claims.setdefault(x_, set()).add(p_)
            two_claims = set()
            for x_, ps in claims.items():
                for p1 in ps:
                    r1, n1 = holes[p1][0].rsplit("-", 1)
                    for p2 in ps:
                        r2, n2 = holes[p2][0].rsplit("-", 1)
                        if r1 == r2 and n1.isdigit() and n2.isdigit() and int(n2) - int(n1) == 1:
                            b1 = (x_, p1) in reached and (p1, x_) in reached
                            b2 = (x_, p2) in reached and (p2, x_) in reached
                            if not b1:
                                two_claims.update([(x_, p1), (p1, x_)])
                            if not b2:
                                two_claims.update([(x_, p2), (p2, x_)])
            # walks confirmed from both ends first, then the others
            walks.sort(key=lambda w: 0 if (w[1] is not None and (w[1], w[0]) in reached) else 1)
            for i, j, n_, why, end in walks:
                both = j is not None and (j, i) in reached and (i, j) in reached
                f.write("%s %-8s %-8s %5d  %-20s %7.1f %7.1f  %s\n" % (side_, holes[i][0], holes[j][0] if j is not None else "-", n_, why, end[0], end[1],
                                                                      "both" if both else ("one" if (i, j) in reached else "")))
                if (i, j) not in reached:
                    continue
                # A walk shorter than 25 pixels (two pads side by side) counts only when a walk
                # comes back from the other pad: the glow between two solder points 13 pixels
                # apart also gives a short one-way walk (seen at U7 pins 11-12, U60 pins 6-7,
                # U70 pins 3-4).
                if n_ < 25 and not both and (i, j) not in linked:
                    continue
                if (i, j) in two_claims:
                    continue
                ri, rj = g.find(i), g.find(j)
                if ri == rj:
                    continue
                total = add(about[ri], about[rj])
                if not possible(total):
                    walk_refused += 1
                    continue
                g.join(ri, rj)
                about[g.find(ri)] = total
                walked += 1
            print(side_, "side walks:", len(walks), " reach a hole with the start confirmed:", len(reached), " joins added:", walked, " refused as impossible:", walk_refused,
                  " left out, two neighbouring pads on one track:", len(two_claims) // 2)
    # The joins that only a looser run makes are NOT put into the traced nets: nothing but the
    # pin rules judges them, and the rules know nothing about holes, connectors and resistors.
    # (Measured: with them 469 chip pins "traced" and 17 nets with side-by-side pins; without,
    # 312 and 9.) They are joined in a group of their own, fg, and written to
    # out/faint-joins.txt in the layout of inferred.txt, so the drawing marks them "inferred".
    # by-eye "track" readings whose point lies on copper in none of the runs do nothing: listed,
    # so that it is seen. (One found by a looser run only is still judged like any looser join.)
    dead = sorted(k for k, v in copper_runs.items() if v[0] == 0)
    print("by-eye track readings:", len(eye_tracks), " with copper at the point in no run:", len(dead))
    for k in sorted(copper_runs):
        print("   %s %s %g,%g: copper in %d of %d runs" % (k[0], k[1], k[2], k[3], copper_runs[k][0], copper_runs[k][1]))

    nets = {}
    for i, h in enumerate(holes):
        nets.setdefault(g.find(i), []).append(i)
    named = []
    for root, mem in nets.items():
        pins = sorted([holes[i][0] for i in mem if holes[i][3] != "via"], key=pin_key)
        vias = len(mem) - len(pins)
        if pins:
            named.append((pins, vias, mem))
    named.sort(key=lambda t: -len(t[0]))
    alone = [t for t in named if len(t[0]) == 1]
    print("nets with chip pins:", len(named), " with one chip pin only:", len(alone))

    import pickle
    # The signals of inferred.txt join traced nets too (the Z80's A11 with the EPROMs' A11). What
    # is inferred later, under the chips and at the looser settings, is judged with those joins
    # in place: sg groups the traced nets by signal, sabout holds what is known of each group.
    # (Judged without them, display chip output MA0 landed on EPROM pin A11, an input, and so,
    # by the signal, on the Z80's A11.)
    sg = Groups(len(holes))
    sabout = {}
    by_sig = {}
    for name_, sig_ in signal_of.items():
        if name_ in index_by_name:
            by_sig.setdefault(sig_, []).append(g.find(index_by_name[name_]))
    for sig_, roots_ in sorted(by_sig.items()):
        rs = sorted({sg.find(r) for r in roots_})
        total = NOTHING
        for r in rs:
            total = add(total, sabout.get(r, about[r]))
        for r in rs[1:]:
            sg.join(rs[0], r)
        sabout[sg.find(rs[0])] = total
        if not possible(total):
            print("inferred.txt: the signal", sig_, "cannot be right with the traced nets it touches")
    state = (holes, parts, g, about, named, top_lanes, index_by_name, sg, sabout)
    pickle.dump(state, open(os.path.join(a.work, "under-state.pkl"), "wb"))
    accepted = under_chip(*state)
    # The looser runs come after the under-chip joins and start from them, so that a join they
    # add is judged together with what is already taken to be joined under the chips. (Judged
    # apart, the two kinds together put display chip output MA0 on the output of inverter U7.)
    fg = Groups(len(holes))
    fabout = {}
    for i in range(len(holes)):                  # start from the signal groups
        if sg.find(i) != i:
            fg.join(sg.find(i), i)
    for s_, total in sabout.items():
        fabout[fg.find(s_)] = total
    for roots_ in accepted:
        rs = sorted({fg.find(r) for r in roots_})
        total = NOTHING
        for r in rs:
            total = add(total, fabout.get(r, about[r]))
        for r in rs[1:]:
            fg.join(rs[0], r)
        fabout[fg.find(rs[0])] = total
    touched = []                                 # one net of every group a looser run added to
    taken = refused = 0
    for lv in range(len(runs) - 2, -1, -1):      # the least loose of the loose runs first
        sets = {}
        for i, r in enumerate(runs[lv]):
            sets.setdefault(r, []).append(i)
        for mem in sets.values():
            rs = sorted({fg.find(g.find(i)) for i in mem})
            if len(rs) < 2:
                continue
            total = NOTHING
            for r in rs:
                total = add(total, fabout.get(r, about[r]))
            if not possible(total):              # also when one of them was impossible before: it must not grow
                refused += 1
                continue
            for r in rs[1:]:
                fg.join(rs[0], r)
            fabout[fg.find(rs[0])] = total
            touched.append(rs[0])
            taken += 1
    print("joins seen only at a looser setting (kept apart, as inferred):", taken, " refused as impossible:", refused)
    with open(os.path.join(HERE, "out", "nets-draft.txt"), "w", newline="\n") as f:
        f.write("# Machine output of pcbtrace.py, NOT CHECKED. It holds false joins and missing joins; see ../README.md.\n# Traced nets only: the tightest copper setting and the walks. What is inferred is in ../inferred.txt,\n# under-chip-joins.txt and faint-joins.txt.\n")
        for n, (pins, vias, mem) in enumerate(named):
            f.write("N%03d (%d pins, %d vias): %s\n" % (n, len(pins), vias, " ".join(pins)))
    fclusters = {}
    for pins, _vias, mem in named:
        fclusters.setdefault(fg.find(g.find(mem[0])), []).append(pins)
    # only the groups a looser run added to: a group that is a signal of inferred.txt or an
    # under-chip group and nothing more is already written down there
    grown = {fg.find(r) for r in touched}
    fclusters = {k_: v_ for k_, v_ in fclusters.items() if k_ in grown}
    with open(os.path.join(HERE, "out", "faint-joins.txt"), "w", newline="\n") as f:
        f.write("# Machine output of pcbtrace.py, NOT CHECKED. Nets that run together only at a looser copper\n"
                "# setting, where faint tracks are found and tracks side by side are joined too. Kept when the\n"
                "# pin rules do not forbid the joined net; nothing else speaks for them. Layout as inferred.txt:\n"
                "# name | pins | reason | multimeter test. The pins of the biggest traced net come first.\n")
        n_faint = 0
        for group in sorted(fclusters.values(), key=lambda gr: pin_key(gr[0][0])):
            if len(group) > 1:
                n_faint += 1
                f.write("FAINT%03d | %s | B6 |\n" % (n_faint, " ".join(p for pins in sorted(group, key=lambda ps: -len(ps)) for p in pins)))
    np.save(os.path.join(a.work, "tlab.npy"), tlab[::S, ::S].astype(np.int32))
    np.save(os.path.join(a.work, "blab.npy"), blab[::S, ::S].astype(np.int32))
    json.dump({"holes": [[h[0], [float(h[1][0]), float(h[1][1])], [float(h[2][0]), float(h[2][1])], h[3],
                          g.find(i), touch[i][0], touch[i][1], ends_raw[i]] for i, h in enumerate(holes)]},
              open(os.path.join(a.work, "holes.json"), "w"))
    for pins, vias, mem in named[:6]:
        print(len(pins), "pins:", " ".join(pins[:60]))


def pin_key(s):
    ref, pin = s.split("-")
    k = 0
    while k < len(ref) and not ref[k].isdigit():
        k += 1
    digits = "".join(ch for ch in pin if ch.isdigit())
    return (ref[:k], int(ref[k:] or 0), pin.rstrip("0123456789"), int(digits or 0))


def cmd_look(a):
    """A picture to check by eye: the photo and the copper groups found, both sides, round one
    pin or hole. Pads carry their pin number, other holes their H number."""
    H = json.load(open(os.path.join(a.work, "holes.json")))["holes"]
    names = [h[0] for h in H]
    if a.at in names:
        c = H[names.index(a.at)]
        ctop, cbot = c[1], c[2]
    else:                                   # "x,y" in component photo pixels
        x, y = [float(v) for v in a.at.split(",")]
        d = [(h[1][0] - x) ** 2 + (h[1][1] - y) ** 2 for h in H]
        c = H[int(np.argmin(d))]
        ctop = (x, y)
        cbot = (c[2][0] + x - c[1][0], c[2][1] + y - c[1][1])
    root = c[4]
    tiles = []
    for side, k, cen, photo, lab in (("top", 1, ctop, load(a.photos, TOP), np.load(os.path.join(a.work, "tlab.npy"))),
                                     ("bot", 2, cbot, load(a.photos, BOT, mirror=True), np.load(os.path.join(a.work, "blab.npy")))):
        x0, y0 = max(0, int(cen[0] - a.w / 2)), max(0, int(cen[1] - a.h / 2))
        ph = photo[y0:y0 + a.h, x0:x0 + a.w]
        lb = lab[y0:y0 + a.h, x0:x0 + a.w]
        rng = np.random.RandomState(5)
        pal = rng.randint(70, 255, (int(lab.max()) + 1, 3)).astype(np.uint8)
        pal[0] = 0
        z = a.zoom
        ph = cv2.resize(ph, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC)
        gr = cv2.resize(pal[lb], None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST)
        for h in H:
            px, py = h[k]
            if x0 <= px < x0 + a.w and y0 <= py < y0 + a.h:
                q = (int((px - x0) * z), int((py - y0) * z))
                txt = h[0].split("-")[1] if h[3] == "pad" else (h[0] if h[3] == "pin" else h[0][1:])
                col = (0, 255, 255) if h[4] == root else (255, 255, 255)
                for im in (ph, gr):
                    cv2.circle(im, q, 3, (0, 0, 255) if h[4] == root else (0, 0, 0), -1)
                cv2.putText(gr, txt, (q[0] - 10, q[1] - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.4, col, 1)
        cv2.putText(ph, side, (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        tiles.append(np.vstack([ph, gr]) if a.stack else np.hstack([ph, gr]))
    sel = tiles if a.side == "both" else [tiles[0] if a.side == "top" else tiles[1]]
    hmax = max(t_.shape[0] for t_ in sel)
    sel = [cv2.copyMakeBorder(t_, 0, hmax - t_.shape[0], 0, 6, cv2.BORDER_CONSTANT) for t_ in sel]
    cv2.imwrite(a.out, np.hstack(sel))


def cmd_walk(a):
    """Draw the walks from the named holes over the photo, to check by eye that each one stays
    on its own track. The picture is cut in strips of 600 photo pixels, enlarged twice."""
    H = json.load(open(os.path.join(a.work, "holes.json")))["holes"]
    names = [h[0] for h in H]
    k = 1 if a.side == "top" else 2
    im = load(a.photos, TOP) if a.side == "top" else load(a.photos, BOT, mirror=True)
    legs = None
    if a.side == "top":
        count = {}
        for n in names:
            if n.startswith("U") and "-" in n:
                r, p = n.split("-")
                count[r] = max(count.get(r, 0), int(p))
        legs = {}
        for i, h in enumerate(H):
            if h[3] == "pad" and h[0].startswith("U"):
                r, p = h[0].split("-")
                o = "%s-%d" % (r, count[r] + 1 - int(p))
                if o in names:
                    v = np.array(h[1], float) - np.array(H[names.index(o)][1], float)
                    legs[i] = tuple(v / np.linalg.norm(v))
    paths = []
    walks = follow_tracks(im, [h[k] for h in H], names, {}, legs, only=[names.index(p) for p in a.pins], paths=paths, straight=read_straight()[a.side])
    cols = [(0, 0, 255), (255, 0, 255), (0, 200, 255), (255, 128, 0), (255, 255, 255), (0, 255, 255)]
    pts = np.array([q[:2] for t in paths for q in t])
    x0, y0 = max(0, int(pts[:, 0].min()) - 25), max(0, int(pts[:, 1].min()) - 25)
    x1, y1 = int(pts[:, 0].max()) + 25, int(pts[:, 1].max()) + 25
    z = 2.0
    wide = cv2.resize(im[y0:y1, x0:x1], None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC)
    for h in H:
        x, y = h[k]
        if x0 <= x < x1 and y0 <= y < y1 and h[3] != "pad":
            cv2.putText(wide, h[0].lstrip("H"), (int((x - x0) * z) + 3, int((y - y0) * z) - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (0, 255, 255), 1)
    for n, ((i, j, steps, why, end), trail) in enumerate(zip(walks, paths)):
        print("%s -> %s  %d pixels, %s at %.0f,%.0f" % (names[i], names[j] if j is not None else "-", steps, why, end[0], end[1]))
        c = cols[n % 6]
        for m, q in enumerate(trail):
            if m % 7 == 0:
                cv2.circle(wide, (int((q[0] - x0) * z), int((q[1] - y0) * z)), 1, c, -1)
        if trail:
            cv2.putText(wide, names[i], (int((trail[0][0] - x0) * z) + 4, int((trail[0][1] - y0) * z) - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.45, c, 1)
            cv2.putText(wide, (names[j] if j is not None else "?") + ("" if why in ("solder", "chip pin") else " " + why),
                        (int((end[0] - x0) * z) + 4, int((end[1] - y0) * z) + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, c, 1)
    strips = [wide[:, s_:s_ + 1200] for s_ in range(0, wide.shape[1], 1200)]
    strips = [cv2.copyMakeBorder(s_, 0, 4, 0, 1200 - s_.shape[1], cv2.BORDER_CONSTANT, value=(60, 60, 60)) for s_ in strips]
    per = max(1, 1400 // strips[0].shape[0])
    for n in range(0, len(strips), per):
        name = "%s-%d.png" % (a.out[:-4], n // per)
        cv2.imwrite(name, np.vstack(strips[n:n + per]))
        print("picture", name)


def cmd_why(a):
    """List every hole on the net of a pin, with the copper group it touches on each side."""
    H = json.load(open(os.path.join(a.work, "holes.json")))["holes"]
    names = [h[0] for h in H]
    tl = np.load(os.path.join(a.work, "tlab.npy"))
    bl = np.load(os.path.join(a.work, "blab.npy"))

    def at(lab, x, y, r=3):
        x, y = int(round(x)), int(round(y))
        w = lab[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].ravel()
        w = w[w > 0]
        if len(w) == 0:
            return 0
        v, n = np.unique(w, return_counts=True)
        return int(v[n.argmax()])

    for pin in a.pins:
        root = H[names.index(pin)][4]
        print("net of", pin)
        for h in H:
            if h[4] == root:
                print("  %-8s top(%4d,%4d) tracks ending here %s, joined group %d; bot(%4d,%4d) g%-6d" % (
                    h[0], h[1][0], h[1][1], h[7], h[5], h[2][0], h[2][1], at(bl, *h[2])))


# Which KiCad library symbol gives the pins of each chip type on the board. The S, AS, ALS and F
# parts are read from the LS symbol of the same number: within the 74 series a number has one
# pin layout whatever the family letters. The types not listed here are in chips-by-hand.txt.
KICAD_SYMBOL = {
    "MK3880N-4": ("CPU", "Z84C00xxP"),        # the Z80 CPU in the 40 pin package
    "27128": ("Memory_EPROM", "27128"),
    "HD46505SP": ("GPU", "MC6845"),           # Hitachi's HD46505 is their MC6845
}


def kicad_pins(folder, lib, name, seen=None):
    """Pins of one symbol of a KiCad symbol library: {pin number: (pin name, electrical type,
    unit)}. The unit is the part of the chip the pin belongs to (one gate, one flip-flop; the
    supply pins are a unit of their own), as KiCad's symbol divides it."""
    text = open(os.path.join(folder, lib + ".kicad_sym"), encoding="utf-8").read()
    i = text.find('\n\t(symbol "%s"' % name)
    if i < 0:
        return None
    depth, j = 0, i + 1
    while True:                                  # to the bracket that closes the symbol
        ch = text[j]
        if ch == '"':
            j = text.index('"', j + 1)
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                break
        j += 1
    block = text[i:j]
    m = re.search(r'\(extends "([^"]+)"\)', block)
    if m:                                        # a symbol that takes its pins from another one
        return kicad_pins(folder, lib, m.group(1))
    units = [(m.start(), int(m.group(1))) for m in re.finditer(r'\(symbol "[^"]+_(\d+)_\d+"', block)]
    pins = {}
    for m in re.finditer(r'\(pin (\w+) \w+.*?\(name "([^"]*)".*?\(number "([^"]*)"', block, re.S):
        unit = max((u for u in units if u[0] < m.start()), default=(0, 0))[1]
        pins[m.group(3)] = (m.group(2), m.group(1), unit)
    return pins


def cmd_pins(a):
    """Write chips.txt: the pins of every chip type in board.txt, from KiCad's symbol library."""
    parts, _points = read_board()
    types = sorted({c["type"].strip("?()") for c in parts})
    lines, missing = [], []
    for ty in types:
        if ty in KICAD_SYMBOL:
            lib, sym = KICAD_SYMBOL[ty]
        else:
            m = re.match(r"(?:N)?74(?:LS|ALS|AS|S|F)?(\d+)$", ty)
            lib, sym = ("74xx", "74LS" + m.group(1)) if m else (None, None)
        pins = kicad_pins(a.kicad, lib, sym) if lib else None
        if not pins:
            missing.append(ty)
            continue
        lines.append("%s  # from KiCad symbol %s:%s" % (ty, lib, sym))
        for n in sorted(pins, key=int):
            lines.append("  %s %s %s %d" % (n, pins[n][0].replace(" ", "_") or "-", pins[n][1], pins[n][2]))
    with open(os.path.join(HERE, "chips.txt"), "w", newline="\n", encoding="utf-8") as f:
        f.write("# Pins of each chip type: pin number, pin name, kind of pin, unit (which gate or flip-flop of the chip).\n"
                "# Written by 'pcbtrace.py pins' from the symbol library that comes with KiCad 9.\n"
                "# The types KiCad has no symbol for are in chips-by-hand.txt.\n")
        f.write("\n".join(lines) + "\n")
    print("written:", len(types) - len(missing), "types; not in KiCad:", " ".join(missing))


def read_chips():
    """{type: {pin number: (name, kind)}} from chips.txt and chips-by-hand.txt."""
    chips = {}
    for fn in ("chips.txt", "chips-by-hand.txt"):
        path = os.path.join(HERE, fn)
        if not os.path.exists(path):
            continue
        cur = None
        for line in open(path, encoding="utf-8"):
            body = line.split("#")[0].rstrip()
            if not body.strip():
                continue
            if not body.startswith(" "):
                cur = chips.setdefault(body.strip(), {})
            else:
                n, name, kind = body.split()[:3]
                cur[n] = (name, kind)
    return chips


def read_units():
    """{type: {pin number: unit}} from the fourth column of chips.txt and chips-by-hand.txt
    (0 where a line has none)."""
    units = {}
    for fn in ("chips.txt", "chips-by-hand.txt"):
        path = os.path.join(HERE, fn)
        if not os.path.exists(path):
            continue
        cur = None
        for line in open(path, encoding="utf-8"):
            body = line.split("#")[0].rstrip()
            if not body.strip():
                continue
            if not body.startswith(" "):
                cur = units.setdefault(body.strip(), {})
            else:
                f = body.split()
                cur[f[0]] = int(f[3]) if len(f) > 3 else 0
    return units


CLOCK_NAMES = ("C", "CP", "CLK")


def pin_tags(pin, table, unit_of, apart_of):
    """What may not share a net with this pin, as tags (group, member): two pins whose tags
    have the same group and different members cannot be on one net.
      - two numbered pins of one family of one chip (A3 with A4, D0 with D1; not the enables
        E1 to E3 of a 74LS138, which are often tied together);
      - the output of a gate with an input of the SAME gate (a gate is a unit of the chip
        whose pins have no names and that has one output);
      - the clock pin of a flip-flop or register with any other pin of the same unit;
      - two pins of one "apart" reading of by-eye.txt."""
    ref, n = pin.split("-")
    tags = set()
    info = table.get(n)
    if info:
        plain = re.sub(r"[_{}~]", "", info[0])
        family = re.sub(r"\d+", "#", plain)
        if plain != family and family != "E#":
            tags.add(((ref, "pins " + family), plain))
        u = unit_of.get(n, 0)
        mates = [k for k in table if unit_of.get(k, 0) == u and table[k][1] != "power_in"] if u else []
        if mates:
            names = [re.sub(r"[_{}~\-]", "", table[k][0]) for k in mates]
            outs = [k for k in mates if table[k][1] == "output"]
            if not any(names) and len(outs) == 1 and info[1] in ("output", "input"):
                tags.add(((ref, "gate %d, its output with its own input:" % u), info[1]))
            clocks = [k for k in mates if re.sub(r"[_{}~]", "", table[k][0]).upper() in CLOCK_NAMES]
            if len(clocks) == 1 and info[1] != "power_in":
                tags.add(((ref, "unit %d, its clock with another of its pins:" % u), "the clock" if n == clocks[0] else "another pin"))
    for r_ in apart_of.get(pin, ()):
        tags.add((("by-eye.txt", "reading %d, seen to be apart:" % r_), pin))
    return tags


def cmd_check(a):
    """Does each draft net make electrical sense? Lists the nets that cannot be right as they
    stand: two or more driving outputs on one net, or +5 V and ground on one net, or a supply pin
    on a net with an output."""
    chips = read_chips()
    parts, _points = read_board()
    type_of = {c["ref"]: c["type"].strip("?()") for c in parts}
    signal_of = read_signals()
    apart_of = read_by_eye()
    units = read_units()
    bad = 0
    nets = 0
    for line in open(os.path.join(HERE, "out", "nets-draft.txt")):
        if not line.startswith("N"):
            continue
        head, pins = line.split(": ")
        pins = pins.split()
        if len(pins) < 2:
            continue
        nets += 1
        outs, sup, three = [], {}, []
        sigs, fams = set(), {}
        for pn in pins:
            if pn in signal_of:
                sigs.add(signal_of[pn])
            ref, n = pn.split("-")
            info = chips.get(type_of.get(ref, ""), {}).get(n)
            if not info:
                continue
            for group, member in pin_tags(pn, chips.get(type_of.get(ref, ""), {}), units.get(type_of.get(ref, ""), {}), apart_of):
                fams.setdefault(group, set()).add(member)
            if info[1] == "output":
                outs.append("%s(%s)" % (pn, info[0]))
            elif info[1] in ("tri_state", "bidirectional"):
                three.append(pn)
            elif info[1] == "power_in":
                sup.setdefault(rail_name(info[0]) or info[0], []).append(pn)
        why = []
        if len(outs) > 1:
            why.append("%d driving outputs: %s" % (len(outs), " ".join(outs)))
        if outs and three:
            why.append("output %s with the three-state or two-way pin %s" % (outs[0], three[0]))
        if len(sup) > 1:
            why.append("two different supply pins: " + " ".join("%s=%s" % (k, v[0]) for k, v in sup.items()))
        if sup and outs:
            why.append("supply pin %s with output %s" % (list(sup.values())[0][0], outs[0]))
        if len(sigs) > 1:
            why.append("signals " + " and ".join(sorted(sigs)))
        for (ref, what), names in fams.items():
            if len(names) > 1:
                why.append("%s %s %s" % (ref, what, " and ".join(sorted(names))))
        if why:
            bad += 1
            if not a.quiet:
                print(head.split(" (")[0], "; ".join(why))
    print("nets of 2+ pins: %d; cannot be right: %d" % (nets, bad))
    # The supply, chip by chip: is the chip's +5 V pin traced to another chip's +5 V pin, and its
    # ground pin to another chip's ground pin? That is also the proof that the chip is numbered
    # the right way round: turned half a turn, its supply pins would land on the other rail.
    net_of = {}
    for line in open(os.path.join(HERE, "out", "nets-draft.txt")):
        if line.startswith("N"):
            head, pins = line.split(": ")
            for pn in pins.split():
                net_of[pn] = (head.split(" ")[0], pins.split())
    for rail in ("+5V", "GND"):
        ok, alone, odd = [], [], []
        for pn in sorted((p for p, s_ in signal_of.items() if s_ == rail), key=pin_key):
            name, pins = net_of.get(pn, ("", [pn]))
            others = [q for q in pins if q != pn and signal_of.get(q) == rail]
            wrong = [q for q in pins if signal_of.get(q) in ("+5V", "GND") and signal_of.get(q) != rail]
            (odd if wrong else ok if others else alone).append(pn)
        print("%s pins traced to another %s pin: %d of %d; on the other rail: %s" % (rail, rail, len(ok), len(ok) + len(alone) + len(odd), " ".join(odd) or "none"))
        if not a.quiet:
            print("  not traced to the rail yet:", " ".join(alone))


def cmd_path(a):
    """How two pins come to be on one net: the chain of holes and copper groups between them.
    Used to find the place of a false join."""
    H = json.load(open(os.path.join(a.work, "holes.json")))["holes"]
    names = [h[0] for h in H]
    src, dst = names.index(a.a), names.index(a.b)
    by = {}
    for i, h in enumerate(H):
        for side, L in (("top", h[5]), ("bot", h[6])):
            if L:
                by.setdefault((side, L), []).append(i)
    prev = {src: None}
    todo = [src]
    while todo and dst not in prev:
        nxt = []
        for i in todo:
            for side, L in (("top", H[i][5]), ("bot", H[i][6])):
                if L:
                    for j in by[(side, L)]:
                        if j not in prev:
                            prev[j] = (i, side, L)
                            nxt.append(j)
        todo = nxt
    if dst not in prev:
        print("not on one net")
        return
    chain = []
    i = dst
    while prev[i] is not None:
        chain.append((i, prev[i][1], prev[i][2]))
        i = prev[i][0]
    print("%s top(%d,%d) bot(%d,%d)" % (H[src][0], H[src][1][0], H[src][1][1], H[src][2][0], H[src][2][1]))
    for i, side, L in reversed(chain):
        print("  over %s copper group %d (%d holes on it) to %s top(%d,%d) bot(%d,%d)" % (
            side, L, len(by[(side, L)]), H[i][0], H[i][1][0], H[i][1][1], H[i][2][0], H[i][2][1]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--photos", required=True)
    ap.add_argument("--work", required=True)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("register").set_defaults(fn=cmd_register)
    sub.add_parser("rows").set_defaults(fn=cmd_rows)
    k = sub.add_parser("look"); k.set_defaults(fn=cmd_look)
    k.add_argument("at"); k.add_argument("out")
    k.add_argument("--w", type=int, default=260); k.add_argument("--h", type=int, default=200)
    k.add_argument("--zoom", type=int, default=4); k.add_argument("--side", default="both")
    k.add_argument("--stack", action="store_true")
    y = sub.add_parser("why"); y.set_defaults(fn=cmd_why); y.add_argument("pins", nargs="+")
    sub.add_parser("build").set_defaults(fn=cmd_build)
    sub.add_parser("under").set_defaults(fn=cmd_under)
    wk = sub.add_parser("walk"); wk.set_defaults(fn=cmd_walk); wk.add_argument("side", choices=["top", "bot"]); wk.add_argument("out"); wk.add_argument("pins", nargs="+")
    sub.add_parser("supply").set_defaults(fn=cmd_supply)
    z = sub.add_parser("pins"); z.set_defaults(fn=cmd_pins); z.add_argument("--kicad", required=True)
    w = sub.add_parser("check"); w.set_defaults(fn=cmd_check); w.add_argument("--quiet", action="store_true")
    q = sub.add_parser("path"); q.set_defaults(fn=cmd_path); q.add_argument("a"); q.add_argument("b")
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    a.fn(a)


if __name__ == "__main__":
    main()




