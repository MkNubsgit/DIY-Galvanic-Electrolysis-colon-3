// Two-layer grid A* for the PCB router. Cells: idx = layer*W*H + y*W + x.
#include <stdint.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>

typedef struct { float f; int idx; } Node;
static Node *heap; static int hn, hcap;
static void hpush(float f, int idx) {
    if (hn == hcap) { hcap = hcap ? hcap * 2 : 1 << 16; heap = realloc(heap, hcap * sizeof(Node)); }
    int i = hn++;
    while (i > 0) { int p = (i - 1) / 2; if (heap[p].f <= f) break; heap[i] = heap[p]; i = p; }
    heap[i].f = f; heap[i].idx = idx;
}
static Node hpop(void) {
    Node top = heap[0], last = heap[--hn]; int i = 0;
    for (;;) { int c = 2 * i + 1; if (c >= hn) break; if (c + 1 < hn && heap[c + 1].f < heap[c].f) c++;
        if (heap[c].f >= last.f) break; heap[i] = heap[c]; i = c; }
    heap[i] = last; return top;
}

// usable: 2*W*H (1 = this net may put a track centre here), viaok: W*H, target: 2*W*H,
// cost: 2*W*H extra cost, starts: cell list. Returns path length written to out (target first), or -1.
int astar(int W, int H, const uint8_t *usable, const uint8_t *viaok, const uint8_t *target, const float *cost,
          const int *starts, int ns, float via_cost, float bend, int tx0, int ty0, int tx1, int ty1,
          int *out, int maxlen) {
    int N = 2 * W * H;
    float *g = malloc(N * sizeof(float)); int *par = malloc(N * sizeof(int)); uint8_t *dir = malloc(N); uint8_t *closed = calloc(N, 1);
    for (int i = 0; i < N; i++) { g[i] = 1e30f; par[i] = -1; dir[i] = 255; }
    hn = 0;
    static const int dx[8] = {1, -1, 0, 0, 1, 1, -1, -1}, dy[8] = {0, 0, 1, -1, 1, -1, 1, -1};
    for (int k = 0; k < ns; k++) { int s = starts[k]; g[s] = 0; hpush(0, s); }
    int found = -1;
    while (hn) {
        Node nd = hpop(); int c = nd.idx;
        if (closed[c]) continue; closed[c] = 1;
        if (target[c]) { found = c; break; }
        int L = c / (W * H), r = c % (W * H), y = r / W, x = r % W;
        for (int k = 0; k < 9; k++) {
            int n, nx = x, ny = y, nl = L; float step;
            if (k < 8) {
                nx = x + dx[k]; ny = y + dy[k];
                if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue;
                n = nl * W * H + ny * W + nx;
                if (!usable[n]) continue;
                if (k >= 4) { // diagonal: both orthogonal neighbours must be clear
                    if (!usable[nl * W * H + y * W + nx] || !usable[nl * W * H + ny * W + x]) continue;
                    step = 1.41421f;
                } else step = 1.0f;
                if (dir[c] != 255 && dir[c] != k) step += bend;
            } else {
                if (!viaok[r]) continue;
                nl = 1 - L; n = nl * W * H + r;
                if (!usable[n]) continue;
                step = via_cost;
            }
            if (closed[n]) continue;
            float ng = g[c] + step + cost[n];
            if (ng < g[n]) {
                g[n] = ng; par[n] = c; dir[n] = (k < 8) ? k : 255;
                int ddx = nx < tx0 ? tx0 - nx : (nx > tx1 ? nx - tx1 : 0);
                int ddy = ny < ty0 ? ty0 - ny : (ny > ty1 ? ny - ty1 : 0);
                int mn = ddx < ddy ? ddx : ddy, mx = ddx < ddy ? ddy : ddx;
                hpush(ng + (mx - mn) + 1.41421f * mn, n);
            }
        }
    }
    int len = -1;
    if (found >= 0) { len = 0; for (int c = found; c >= 0 && len < maxlen; c = par[c]) out[len++] = c; }
    free(g); free(par); free(dir); free(closed);
    return len;
}
