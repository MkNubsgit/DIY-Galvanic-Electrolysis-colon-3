# Grid router for the rev C board: 0.25 mm grid, two layers, 0.25 mm tracks, 0.15 mm clearance,
# 0.6/0.3 mm vias. Reads pads.json, writes routes.json.
import json, math, ctypes, sys, time
import numpy as np

G = 0.25; WT = 0.25; CL = 0.15; MG = 0.05
R_PAD = CL + WT / 2 + MG          # keep-out around pad copper, to a track centre
R_TR = WT + CL + MG               # track centre to track centre
VD, VDR = 0.6, 0.3
R_VIA = VD / 2 + CL + WT / 2 + MG
EDGE = 0.4 + WT / 2
CORNER = 6.0                      # case hold-down posts at the board corners

D = json.load(open('pads.json'))
BW, BH = D['w'], D['h']
W, H = int(round(BW / G)) + 1, int(round(BH / G)) + 1
xs = np.arange(W) * G; ys = np.arange(H) * G
XX, YY = np.meshgrid(xs, ys)

lib = ctypes.CDLL('./astar.so')
lib.astar.restype = ctypes.c_int
P = ctypes.POINTER
lib.astar.argtypes = [ctypes.c_int, ctypes.c_int, P(ctypes.c_uint8), P(ctypes.c_uint8), P(ctypes.c_uint8), P(ctypes.c_float),
                      P(ctypes.c_int), ctypes.c_int, ctypes.c_float, ctypes.c_float, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                      P(ctypes.c_int), ctypes.c_int]

pads = D['pads']
netnames = sorted({p['net'] for p in pads if p['net']})
NID = {n: i for i, n in enumerate(netnames)}
for k, p in enumerate(pads):
    p['nid'] = NID[p['net']] if p['net'] else 10000 + k
    p['layers'] = (0, 1) if p['th'] else (0,)

def pad_dist(p, X, Y):
    dx = np.abs(X - p['x']); dy = np.abs(Y - p['y'])
    if p['shape'] == 'circle':
        return np.maximum(np.hypot(dx, dy) - p['w'] / 2, 0)
    return np.hypot(np.maximum(dx - p['w'] / 2, 0), np.maximum(dy - p['h'] / 2, 0))

def window(x, y, r):
    i0 = max(int((x - r) / G) - 1, 0); i1 = min(int((x + r) / G) + 2, W)
    j0 = max(int((y - r) / G) - 1, 0); j1 = min(int((y + r) / G) + 2, H)
    return j0, j1, i0, i1

# ---- static layers: edges, pads ----
hard = np.zeros((2, H, W), bool)
edge = (XX < EDGE) | (YY < EDGE) | (XX > BW - EDGE) | (YY > BH - EDGE)
for cx in (0, BW):
    for cy in (0, BH):
        edge |= (np.abs(XX - cx) < CORNER) & (np.abs(YY - cy) < CORNER)
hard[:] = edge
padacc = np.full((2, H, W), -1, np.int32)
via_forbid = edge.copy()
pad_claims = []      # (layer, j0,j1,i0,i1, mask, nid)
for p in pads:
    r = max(p['w'], p['h']) / 2 + R_PAD + 0.6
    j0, j1, i0, i1 = window(p['x'], p['y'], r)
    d = pad_dist(p, XX[j0:j1, i0:i1], YY[j0:j1, i0:i1])
    # access: the track disc fits inside the pad
    if p['shape'] == 'circle':
        acc = np.hypot(XX[j0:j1, i0:i1] - p['x'], YY[j0:j1, i0:i1] - p['y']) <= p['w'] / 2 - WT / 2
    else:
        acc = (np.abs(XX[j0:j1, i0:i1] - p['x']) <= p['w'] / 2 - WT / 2 + 1e-6) & (np.abs(YY[j0:j1, i0:i1] - p['y']) <= p['h'] / 2 - WT / 2 + 1e-6)
    p['acc'] = (j0, i0, acc)
    for L in p['layers']:
        pad_claims.append((L, j0, j1, i0, i1, d <= R_PAD, p['nid']))
        if p['net']:
            sub = padacc[L, j0:j1, i0:i1]; sub[acc] = p['nid']
    vf = d <= ((VD / 2 + CL + 0.3) if p['th'] else (VD / 2 + CL))
    via_forbid[j0:j1, i0:i1] |= vf

routes = {}          # nid -> list of (cells array of (L, j, i)), vias list of (j,i)

def build_owner(skip=()):
    own = np.full((2, H, W), -1, np.int32)
    def claim(L, j0, j1, i0, i1, m, nid):
        sub = own[L, j0:j1, i0:i1]
        free = m & (sub == -1); sub[free] = nid
        clash = m & (sub >= 0) & (sub != nid); sub[clash] = -3
    for c in pad_claims: claim(*c)
    for nid, rr in routes.items():
        if nid in skip: continue
        for cells, vias in rr:
            claim_path(own, cells, vias, nid, claim)
    own[hard] = -2
    return own

DISK_T = [(dj, di) for dj in range(-3, 4) for di in range(-3, 4) if math.hypot(dj, di) * G <= R_TR]
DISK_V = [(dj, di) for dj in range(-4, 5) for di in range(-4, 5) if math.hypot(dj, di) * G <= R_VIA]
VCHK = [(dj, di) for dj in (-1, 0, 1) for di in (-1, 0, 1)]

def claim_path(own, cells, vias, nid, claim=None):
    for L, j, i in cells:
        for dj, di in DISK_T:
            jj, ii = j + dj, i + di
            if 0 <= jj < H and 0 <= ii < W:
                o = own[L, jj, ii]
                if o == -1: own[L, jj, ii] = nid
                elif o >= 0 and o != nid: own[L, jj, ii] = -3
    for j, i in vias:
        for L in (0, 1):
            for dj, di in DISK_V:
                jj, ii = j + dj, i + di
                if 0 <= jj < H and 0 <= ii < W:
                    o = own[L, jj, ii]
                    if o == -1: own[L, jj, ii] = nid
                    elif o >= 0 and o != nid: own[L, jj, ii] = -3

def usable_for(own, nid):
    u = (own == -1) | (own == nid) | (padacc == nid)
    u &= ~hard
    return u

def viaok_for(u):
    v = u[0] & u[1]
    ok = v.copy()
    for dj, di in VCHK:
        sh = np.zeros_like(v);
        sj0, sj1 = max(dj, 0), H + min(dj, 0); si0, si1 = max(di, 0), W + min(di, 0)
        sh[sj0 - dj:sj1 - dj, si0 - di:si1 - di] = v[sj0:sj1, si0:si1]
        ok &= sh
    ok &= ~via_forbid
    return ok

def run_astar(u, vok, target, cost, starts, via_cost=6.0, bend=0.15):
    tl = np.argwhere(target)
    ty0, tx0 = tl[:, 1].min(), tl[:, 2].min(); ty1, tx1 = tl[:, 1].max(), tl[:, 2].max()
    u8 = np.ascontiguousarray(u, np.uint8); v8 = np.ascontiguousarray(vok, np.uint8); t8 = np.ascontiguousarray(target, np.uint8)
    c32 = np.ascontiguousarray(cost, np.float32)
    st = np.ascontiguousarray(starts, np.int32)
    out = np.zeros(200000, np.int32)
    n = lib.astar(W, H, u8.ctypes.data_as(P(ctypes.c_uint8)), v8.ctypes.data_as(P(ctypes.c_uint8)), t8.ctypes.data_as(P(ctypes.c_uint8)),
                  c32.ctypes.data_as(P(ctypes.c_float)), st.ctypes.data_as(P(ctypes.c_int)), len(st), via_cost, bend,
                  int(tx0), int(ty0), int(tx1), int(ty1), out.ctypes.data_as(P(ctypes.c_int)), len(out))
    if n < 0: return None
    path = []
    for c in out[:n][::-1]:
        L, r = divmod(int(c), W * H); j, i = divmod(r, W); path.append((L, j, i))
    return path

def acc_cells(p, nid):
    j0, i0, acc = p['acc']
    cs = []
    for L in p['layers']:
        for (a, b) in np.argwhere(acc):
            cs.append((L, j0 + a, i0 + b))
    return cs

def route_net(nid, own, soft=False):
    ps = [p for p in pads if p['nid'] == nid]
    tree = np.zeros((2, H, W), bool)
    done = [ps[0]]; rest = ps[1:]
    for L, j, i in acc_cells(ps[0], nid): tree[L, j, i] = True
    paths = []
    u = usable_for(own, nid)
    if soft:
        cost = np.where((own >= 0) & (own != nid) | (own == -3), 40.0, 0.0).astype(np.float32)
        u = ~hard & ~((own >= 10000))
        # never through other pads' copper
        for p in pads:
            if p['nid'] != nid:
                j0, i0, acc = p['acc']
                for L in p['layers']:
                    sub = u[L, j0:j0 + acc.shape[0], i0:i0 + acc.shape[1]]; sub[acc] = False
    else:
        cost = np.zeros((2, H, W), np.float32)
    while rest:
        # nearest remaining pad to any connected pad
        best = min(rest, key=lambda q: min(math.hypot(q['x'] - d_['x'], q['y'] - d_['y']) for d_ in done))
        starts = [L * W * H + j * W + i for (L, j, i) in acc_cells(best, nid) if u[L, j, i]]
        if not starts: return None, best
        vok = viaok_for(u)
        path = run_astar(u, vok, tree, cost, starts)
        if path is None: return None, best
        vias = [(path[k][1], path[k][2]) for k in range(1, len(path)) if path[k][0] != path[k - 1][0]]
        paths.append((path, vias))
        for L, j, i in path: tree[L, j, i] = True
        for L, j, i in acc_cells(best, nid): tree[L, j, i] = True
        if not soft:
            claim_path(own, path, vias, nid)
            for L, j, i in path:
                pass
            u = usable_for(own, nid)
        rest.remove(best); done.append(best)
    return paths, None

def span(nid):
    ps = [p for p in pads if p['nid'] == nid]
    return (max(p['x'] for p in ps) - min(p['x'] for p in ps)) + (max(p['y'] for p in ps) - min(p['y'] for p in ps))

order = sorted([NID[n] for n in netnames if n != 'GND'], key=span) + [NID['GND']]
t0 = time.time()
queue = list(order)
rips = {}
failed = []
own = build_owner()
it = 0
while queue and it < 400:
    it += 1
    nid = queue.pop(0)
    paths, bad = route_net(nid, own)
    if paths is not None:
        routes[nid] = paths
        continue
    # find which nets block it, rip them up and try again
    rips[nid] = rips.get(nid, 0) + 1
    if rips[nid] > 6:
        failed.append(netnames[nid]); print('give up', netnames[nid]); continue
    own_soft = build_owner()
    sp, _ = route_net(nid, own_soft, soft=True)
    culprits = set()
    if sp:
        for path, vias in sp:
            for L, j, i in path:
                o = own_soft[L, j, i]
                if o >= 0 and o != nid and o < 10000: culprits.add(int(o))
                if o == -3:
                    for dj, di in DISK_T:
                        pass
    # -3 cells: find nets near the path
    if sp:
        for path, vias in sp:
            for L, j, i in path[::3]:
                for onid, rr in routes.items():
                    if onid in culprits: continue
                    for cells, vv in rr:
                        if any(c[0] == L and abs(c[1] - j) <= 2 and abs(c[2] - i) <= 2 for c in cells[::1]):
                            culprits.add(onid); break
    culprits.discard(nid)
    print('rip for', netnames[nid], '->', [netnames[c] for c in culprits])
    for c in culprits:
        routes.pop(c, None)
        if c not in queue: queue.append(c)
    queue.insert(0, nid)
    own = build_owner()
print('routed', len(routes), 'of', len(netnames), 'failed', failed, '%.1fs' % (time.time() - t0))

# ---- write segments ----
def simplify(path):
    segs = []; vias = []
    k = 0
    while k < len(path) - 1:
        L, j, i = path[k]
        if path[k + 1][0] != L:
            vias.append((i * G, j * G)); k += 1; continue
        d = (path[k + 1][1] - j, path[k + 1][2] - i)
        m = k + 1
        while m + 1 < len(path) and path[m + 1][0] == L and (path[m + 1][1] - path[m][1], path[m + 1][2] - path[m][2]) == d:
            m += 1
        segs.append((L, i * G, j * G, path[m][2] * G, path[m][1] * G)); k = m
    return segs, vias
out = {'segments': [], 'vias': [], 'failed': failed}
for nid, rr in routes.items():
    for path, _ in rr:
        s, v = simplify(path)
        for L, x1, y1, x2, y2 in s: out['segments'].append(dict(layer=L, x1=x1, y1=y1, x2=x2, y2=y2, net=netnames[nid]))
        for x, y in v: out['vias'].append(dict(x=x, y=y, net=netnames[nid]))
json.dump(out, open('routes.json', 'w'))
print('segments', len(out['segments']), 'vias', len(out['vias']))
