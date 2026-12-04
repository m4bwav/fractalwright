"""fw_erode: stream-power fluvial erosion with multiple-flow-direction drainage, then a talus slump pass.

harvestwright: napali https://github.com/Leonxlnx/napali tier - 2026-12-03
Method idea (stream power law, MFD drainage, talus slumping, pinned sea cells) from the napali notes;
code written fresh in NumPy. Used by `fw.py terrain --erode N`.
harvestwright: procedural-alpine-lake https://github.com/Leonxlnx/procedural-alpine-lake tier - 2026-12-04
`fill_depressions` and `--fill` (depression filling before routing) from that repo's README method list;
unlicensed source, so ideas only: priority-flood with epsilon as in Barnes, Lehman and Mulla (2014).

Units: the domain is 1 wide and the height range is `relief` (default 0.25), so a slope is rise over run
in those units. Border cells are fixed outlets; with sea pinning, cells at height <= 0 are fixed too.
"""
import heapq
import math

import numpy as np

# 8 neighbours (dy, dx) and their distances in cells
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
DIST = np.array([math.hypot(dy, dx) for dy, dx in DIRS])


def _neighbours(h):
    """Stack (8, n, m) of neighbour heights; edges padded with the cell's own height (no flow off the grid)."""
    p = np.pad(h, 1, mode="edge")
    n, m = h.shape
    return np.stack([p[1 + dy:1 + dy + n, 1 + dx:1 + dx + m] for dy, dx in DIRS])


def _shift_in(w):
    """w[d] is what each cell sends in direction d; return what each cell receives, summed over d."""
    n, m = w.shape[1:]
    out = np.zeros((n, m))
    for d, (dy, dx) in enumerate(DIRS):
        p = np.pad(w[d], 1)
        out += p[1 - dy:1 - dy + n, 1 - dx:1 - dx + m]
    return out


def flow_weights(h, p=1.1):
    """MFD outflow shares: each downhill neighbour gets slope^p over the sum (cell units)."""
    drop = (h[None] - _neighbours(h)) / DIST[:, None, None]
    s = np.where(drop > 0, drop, 0.0) ** p
    tot = s.sum(0)
    return np.divide(s, tot, out=np.zeros_like(s), where=tot > 0)


def fill_depressions(h, fixed, eps=1e-3):
    """Priority-flood with epsilon (Barnes, Lehman and Mulla 2014): raise every free cell that cannot drain to a
    fixed cell to its spill height plus eps per cell of path, so all water reaches an outlet. Heights in cell units;
    fixed cells are the outlets and stay as given. Only raises cells, never lowers them."""
    h = np.array(h, float)
    n, m = h.shape
    done = fixed.copy()
    pq = [(h[i, j], i, j) for i, j in zip(*np.nonzero(fixed))]
    heapq.heapify(pq)
    while pq:
        z, i, j = heapq.heappop(pq)
        for dy, dx in DIRS:
            y, x = i + dy, j + dx
            if 0 <= y < n and 0 <= x < m and not done[y, x]:
                done[y, x] = True
                if h[y, x] <= z + eps:
                    h[y, x] = z + eps
                heapq.heappush(pq, (h[y, x], y, x))
    return h


def interior_sinks(h, fixed):
    """Count free cells with no strictly lower neighbour: water routed there never reaches an outlet."""
    low = (h[None] - _neighbours(h) > 0).any(0)
    return int((~low & ~fixed).sum())


def drainage_area(h, fixed=None, p=1.1, A=None, sweeps=None):
    """Drainage area in cells (each cell contributes 1) by Jacobi sweeps A = 1 + inflow, warm-started from A.
    Fixed cells pass nothing on (they are outlets)."""
    w = flow_weights(h, p)
    if fixed is not None:
        w[:, fixed] = 0.0
    if A is None:
        A = np.ones_like(h)
    sweeps = sweeps or 4 * max(h.shape)
    for _ in range(sweeps):
        nxt = 1.0 + _shift_in(w * A[None])
        if np.abs(nxt - A).max() < 1e-6:
            return nxt
        A = nxt
    return A


def talus(h, angle_deg, fixed, iters=4000):
    """Thermal pass: move half the largest excess over the talus slope to lower neighbours, in proportion,
    until no free cell is steeper than the angle (stop when the largest excess is under 0.002 cell heights, about 0.05 degrees). Heights in cell units."""
    t = math.tan(math.radians(angle_deg))
    lim = t * DIST[:, None, None]
    h = h.copy()
    for _ in range(iters):
        ex = h[None] - _neighbours(h) - lim
        ex = np.where(ex > 0, ex, 0.0)
        ex[:, fixed] = 0.0
        mx = ex.max(0)
        if mx.max() < 2e-3:
            break
        tot = ex.sum(0)
        move = 0.5 * mx  # half the steepest excess per step; shares split it over the steep neighbours
        share = np.divide(ex, tot, out=np.zeros_like(ex), where=tot > 0) * move
        gain = _shift_in(share)
        gain[fixed] = 0.0
        h = h - move + gain
    return h


def erode(z, n_iter, K=0.01, m=0.5, talus_deg=35.0, relief=0.25, sea=False, p=1.1, fill=False):
    """Erode heightfield z (any units) for n_iter stream-power steps, then slump to talus_deg.
    fill=True fills depressions before every routing step and once after talus, so channels run to the
    outlets instead of ending in pits (filled pits become gently sloped flats, like lakes).
    Returns (eroded z in the input units, drainage area in cells)."""
    z = np.asarray(z, float)
    lo, span = z.min(), (np.ptp(z) or 1.0)
    n = z.shape[0]
    h = (z - lo) / span * relief * n          # heights in cell units: slope = rise / run directly
    fixed = np.zeros(z.shape, bool)
    fixed[0, :] = fixed[-1, :] = fixed[:, 0] = fixed[:, -1] = True
    if sea:
        fixed |= z <= 0
    A = None
    for _ in range(n_iter):
        if fill:
            h = fill_depressions(h, fixed)
        A = drainage_area(h, fixed, p, A, sweeps=8)
        nb = _neighbours(h)
        S = ((h[None] - nb) / DIST[:, None, None]).max(0).clip(min=0)
        dh = K * A ** m * S
        new = np.maximum(h - dh, nb.min(0))     # never cut below the lowest neighbour
        h = np.where(fixed | (new > h), h, new)
    h = talus(h, talus_deg, fixed)
    if fill:
        h = fill_depressions(h, fixed)
    A = drainage_area(h, fixed, p, A)
    return np.where(fixed, z, h / (relief * n) * span + lo), A  # fixed cells exactly as given


def outlet_share(A, fixed):
    """Share of the free cells' water that arrives at a fixed outlet (1.0 when nothing is trapped in a pit)."""
    return float((A[fixed] - 1).sum() / max(int((~fixed).sum()), 1))


def max_free_slope(z, span, relief=0.25, fixed_border=True):
    """Largest slope from a free (non-border) cell to a lower neighbour, in degrees, in erode's units
    (span = height range of the field before erosion)."""
    z = np.asarray(z, float)
    h = z / span * relief * z.shape[0]
    s = ((h[None] - _neighbours(h)) / DIST[:, None, None]).max(0)
    if fixed_border:
        s = s[1:-1, 1:-1]
    return math.degrees(math.atan(max(float(s.max()), 0.0)))


def area_slope(A, bins=12):
    """Log-log slope of the drainage-area histogram (density vs area); negative for a channel network."""
    a = A.ravel()
    edges = np.logspace(0, math.log10(a.max() + 1), bins + 1)
    cnt, e = np.histogram(a, edges)
    dens = cnt / np.diff(e)
    x = np.sqrt(e[:-1] * e[1:])
    ok = dens > 0
    return float(np.polyfit(np.log(x[ok]), np.log(dens[ok]), 1)[0])
