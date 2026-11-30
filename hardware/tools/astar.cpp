// 2-layer grid A* for tools/router.py (built with `python -m ziglang c++ -O2 -shared`).
// lg[2*H*W]: 1 = cell legal for the current net on that layer; vlg[H*W]: 1 = via legal.
// tgt[2*H*W]: 1 = target cell. src: nsrc triples (layer, i, j). Writes path triples into out.
// Returns path length (cells) or -1 (unreachable) / -2 (out buffer too small).
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <queue>
#include <vector>

extern "C" {
#ifdef _WIN32
__declspec(dllexport)
#endif
int astar2(const uint8_t* lg, const uint8_t* vlg, const uint8_t* tgt, int H, int W, const int* src, int nsrc,
           int viaCost, int prefPenalty, int* out, int maxOut) {
  const int N = H * W;
  // target bounding box for the heuristic
  int ti0 = H, ti1 = -1, tj0 = W, tj1 = -1;
  for (int L = 0; L < 2; ++L)
    for (int k = 0; k < N; ++k)
      if (tgt[L * N + k]) {
        int i = k / W, j = k % W;
        if (i < ti0) ti0 = i;
        if (i > ti1) ti1 = i;
        if (j < tj0) tj0 = j;
        if (j > tj1) tj1 = j;
      }
  if (ti1 < 0) return -1;
  auto h = [&](int i, int j) {
    int di = i < ti0 ? ti0 - i : i > ti1 ? i - ti1 : 0;
    int dj = j < tj0 ? tj0 - j : j > tj1 ? j - tj1 : 0;
    int mx = di > dj ? di : dj, mn = di > dj ? dj : di;
    return 10 * mx + 4 * mn;
  };
  std::vector<int32_t> g(2 * N, INT32_MAX);
  std::vector<int32_t> par(2 * N, -1);
  typedef std::pair<int32_t, int32_t> QE;   // (f, node)
  std::priority_queue<QE, std::vector<QE>, std::greater<QE>> q;
  for (int s = 0; s < nsrc; ++s) {
    int L = src[3 * s], i = src[3 * s + 1], j = src[3 * s + 2];
    if (i < 0 || i >= H || j < 0 || j >= W) continue;
    int node = L * N + i * W + j;
    if (!lg[node]) continue;
    g[node] = 0;
    q.push(QE(h(i, j), node));
  }
  static const int DI[8] = {0, 0, 1, -1, 1, 1, -1, -1};
  static const int DJ[8] = {1, -1, 0, 0, 1, -1, 1, -1};
  static const int DC[8] = {10, 10, 10, 10, 14, 14, 14, 14};
  int found = -1;
  while (!q.empty()) {
    QE e = q.top();
    q.pop();
    int node = e.second;
    int L = node / N, rem = node % N, i = rem / W, j = rem % W;
    if (e.first - h(i, j) > g[node]) continue;   // stale
    if (tgt[node]) { found = node; break; }
    int gc = g[node];
    for (int d = 0; d < 8; ++d) {
      int ni = i + DI[d], nj = j + DJ[d];
      if (ni < 0 || ni >= H || nj < 0 || nj >= W) continue;
      int nn = L * N + ni * W + nj;
      if (!lg[nn]) continue;
      if (d >= 4 && !(lg[L * N + ni * W + j] && lg[L * N + i * W + nj])) continue;   // no corner cutting
      // layer preference: top runs horizontal, bottom runs vertical
      bool against = (L == 0 && DJ[d] == 0) || (L == 1 && DI[d] == 0);
      int ng = gc + DC[d] + (against ? prefPenalty : 0);
      if (ng < g[nn]) {
        g[nn] = ng;
        par[nn] = node;
        q.push(QE(ng + h(ni, nj), nn));
      }
    }
    if (vlg[rem]) {
      int nn = (1 - L) * N + rem;
      int ng = gc + viaCost;
      if (lg[nn] && ng < g[nn]) {
        g[nn] = ng;
        par[nn] = node;
        q.push(QE(ng + h(i, j), nn));
      }
    }
  }
  if (found < 0) return -1;
  int len = 0;
  for (int k = found; k >= 0; k = par[k]) ++len;
  if (len > maxOut) return -2;
  int k = found;
  for (int p = len - 1; p >= 0; --p) {
    int L = k / N, rem = k % N;
    out[3 * p] = L;
    out[3 * p + 1] = rem / W;
    out[3 * p + 2] = rem % W;
    k = par[k];
  }
  return len;
}
}
