#include <unordered_map>
// Two-budget search for PAR-2 disclosure. C++17 with 128-bit integers (GCC,
// Clang). A hidden record has losses (a,b). Feasible q-subsets have total
// losses <= (u,v).
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <utility>
#include <vector>
using I = int64_t;
using Big = __int128;
using namespace std;
struct Cell {
  I a, b, v;
  int id;
};
static constexpr I D = I(1) << 22;
struct Count {
  I rect = 0, leaf = 0, branch = 0;
};
static bool ordercost(const Cell &i, const Cell &j) {
  return i.v == j.v ? i.id < j.id : i.v < j.v;
}
struct Group {
  int kind;
  vector<Cell> a;
  vector<I> lo_x, lo_y, tot;
  void setup() {
    if (kind == 0)
      sort(a.begin(), a.end(),
           [](auto v, auto w) { return v.b == w.b ? v.id < w.id : v.b < w.b; });
    else
      sort(a.begin(), a.end(),
           [](auto v, auto w) { return v.a == w.a ? v.id < w.id : v.a < w.a; });
    int n = a.size();
    lo_x.resize(n + 1, 0);
    lo_y.resize(n + 1, 0);
    tot.resize(n + 1, 0);
    for (int i = 0; i < n; i++) {
      lo_x[i + 1] = lo_x[i] + a[i].a;
      lo_y[i + 1] = lo_y[i] + (kind == 2 ? a[n - 1 - i].b : a[i].b);
      tot[i + 1] = tot[i] + a[i].a + a[i].b;
    }
  }
};
// Classify equal first cost, equal second cost, and equal total loss groups.
// Return -1 for "unresolved", 0 for "impossible", 1 with a selection for "yes".
static int grouped(vector<Cell> rem, int q, I u, I v, vector<int> &answer) {
  vector<Group> groups;
  while (!rem.empty()) {
    if (groups.size() >= 5)
      return -1;
    int top = 0, kind = -1;
    I z = 0;
    auto key = [](Cell a, int k) {
      return k == 0 ? a.a : k == 1 ? a.b : a.a + a.b;
    };
    for (int k = 2; k >= 0; k--) {
      unordered_map<I, int> c;
      for (auto x : rem) {
        I r = key(x, k);
        int n = ++c[r];
        if (n > top) {
          top = n;
          kind = k;
          z = r;
        }
      }
    }
    groups.emplace_back();
    Group &g = groups.back();
    g.kind = kind;
    vector<Cell> next;
    for (auto x : rem) {
      if (key(x, kind) == z)
        g.a.push_back(x);
      else
        next.push_back(x);
    }
    rem = move(next);
    g.setup();
  }
  sort(groups.begin(), groups.end(),
       [](const auto &a, const auto &b) { return a.a.size() < b.a.size(); });
  int n = groups.size();
  vector<int> ns(n), suffix(n + 1, 0);
  for (int i = n - 1; i >= 0; --i)
    suffix[i] = suffix[i + 1] + groups[i].a.size();
  bool unsure = false;
  int work = 0;
  auto rec = [&](auto &self, int i, int k, I sx, I sy, I sum) -> bool {
    if (work++ > 100000) {
      unsure = true;
      return false;
    }
    if (i < n) {
      auto &g = groups[i];
      int nmin = max(0, k - suffix[i + 1]);
      int nmax = min(int(g.a.size()), k);
      for (int j = nmin; j <= nmax; j++) {
        if (sx + g.lo_x[j] > u || sy + g.lo_y[j] > v || sum + g.tot[j] > u + v)
          break;
        ns[i] = j;
        if (self(self, i + 1, k - j, sx + g.lo_x[j], sy + g.lo_y[j],
                 sum + g.tot[j]))
          return true;
      }
      return false;
    }
    // For an equal-sum group, traverse consecutive index windows of size ns.
    // Every step increases the first loss and decreases the second.
    vector<int> pos(n);
    for (int j = 0; j < n && sum - sx > v; j++) {
      const auto &g = groups[j];
      if (g.kind != 2 || ns[j] == 0)
        continue;
      while (sum - sx > v && pos[j] + ns[j] < int(g.a.size())) {
        I d = g.a[pos[j] + ns[j]].a - g.a[pos[j]].a;
        if (sx + d > u) {
          unsure = true;
          return false;
        }
        sx += d;
        pos[j]++;
      }
    }
    if (sum - sx > v) {
      unsure = true;
      return false;
    }
    for (int j = 0; j < n; j++)
      for (int l = 0; l < ns[j]; l++)
        answer.push_back(groups[j].a[l + pos[j]].id);
    return true;
  };
  if (rec(rec, 0, q, 0, 0, 0))
    return 1;
  return unsure ? -1 : 0;
}

static bool search(vector<Cell> t, int q, I u, I v, bool leaf, Count &count,
                   vector<int> *answer) {
  if (u < 0 || v < 0 || int(t.size()) < q)
    return false;
  if (q == 0)
    return true;
  if (++count.branch > 20000000)
    throw 1; // no silent acceptance
  if (leaf) {
    t.erase(remove_if(t.begin(), t.end(),
                      [&](auto a) { return a.a > u || a.b > v; }),
            t.end());
    if (int(t.size()) < q)
      return false;
  }
  int n = t.size();
  auto accept = [&]() {
    if (answer)
      for (int z = 0; z < q; ++z)
        answer->push_back(t[z].id);
    return true;
  };
  if (leaf && q == 1)
    return accept();
  if (leaf && q == 2) {
    sort(t.begin(), t.end(),
         [](auto a, auto b) { return a.a == b.a ? a.id < b.id : a.a < b.a; });
    int best = 0;
    for (int j = 1; j < n; j++) {
      if (t[best].a + t[j].a <= u && t[best].b + t[j].b <= v) {
        answer->push_back(t[best].id);
        answer->push_back(t[j].id);
        return true;
      }
      if (t[j].b < t[best].b)
        best = j;
    }
    // High-a partner may need an earlier prefix, hence use a full check.
    for (int i = 0; i < n; i++)
      for (int j = i + 1; j < n && t[i].a + t[j].a <= u; j++) {
        if (t[i].b + t[j].b <= v) {
          answer->push_back(t[i].id);
          answer->push_back(t[j].id);
          return true;
        }
      }
    return false;
  }
  if (n == q) {
    for (auto h : t) {
      u -= h.a;
      v -= h.b;
    }
    return u >= 0 && v >= 0 && accept();
  }
  // For a non-negative integer mixture, no feasible q-set can beat
  // the q cheapest cells on that mixture. Missing a separating direction
  // only triggers more branching. Every exclusion is an integer inequality.
  I lo = 0, hi = D, chosen = 0;
  Big best = Big(1) << 100;
  auto cut = [&](I w) {
    for (auto &x : t)
      x.v = w * x.a + (D - w) * x.b;
    nth_element(t.begin(), t.begin() + q, t.end(), ordercost);
  };
  while (lo <= hi) {
    I w = (lo + hi) / 2;
    cut(w);
    I x = u, y = v;
    for (int z = 0; z < q; ++z) {
      x -= t[z].a;
      y -= t[z].b;
    }
    if (x >= 0 && y >= 0)
      return accept();
    Big slack = Big(x) * w + Big(y) * (D - w);
    if (slack < 0)
      return false;
    if (slack < best) {
      best = slack;
      chosen = w;
    }
    if (x < 0)
      lo = w + 1;
    else
      hi = w - 1;
  }
  if (!leaf)
    return true; // refine this rectangle, never accept its relaxation
  cut(chosen);
  I in = 0, out = t[q].v;
  for (int z = 0; z < q; z++)
    in = max(in, t[z].v);
  // An exchange exceeding the slack cannot occur in any feasible selection.
  vector<Cell> rem;
  rem.reserve(n);
  int k = q;
  auto before = answer->size();
  auto fail = [&]() {
    answer->resize(before);
    return false;
  };
  for (int z = 0; z < n; z++) {
    auto h = t[z];
    if (z < q && out - h.v > best) {
      u -= h.a;
      v -= h.b;
      --k;
      answer->push_back(h.id);
    } else if (z < q || h.v - in <= best)
      rem.push_back(h);
  }
  if (u < 0 || v < 0 || int(rem.size()) < k)
    return fail();
  if (k == 0)
    return true;
  if (rem.size() >= 12 && k >= 3) {
    int res = grouped(rem, k, u, v, *answer);
    if (res == 0)
      return fail();
    if (res == 1)
      return true;
  }
  // Prefer the pivot among duplicate vectors. A feasible set minimizing total
  // a+b and preferring the pivot includes all strict predecessors if it
  // contains the pivot, and no weak successor otherwise.
  auto it = rem.begin();
  int score = 0;
  for (auto jt = rem.begin(); jt != rem.end(); ++jt) {
    int better = 0, worse = 0;
    for (auto h : rem) {
      better += h.a <= jt->a && h.b <= jt->b && (h.a < jt->a || h.b < jt->b);
      worse += h.a >= jt->a && h.b >= jt->b;
    }
    int mark = (min(k, better) + 1) * worse;
    if (mark > score) {
      score = mark;
      it = jt;
    }
  }
  Cell p = *it;
  rem.erase(it);
  vector<Cell> inc, exc;
  int need = k - 1;
  I r = u - p.a, s = v - p.b;
  auto base = answer->size();
  answer->push_back(p.id);
  for (auto h : rem) {
    if (h.a <= p.a && h.b <= p.b && (h.a < p.a || h.b < p.b)) {
      --need;
      r -= h.a;
      s -= h.b;
      answer->push_back(h.id);
    } else
      inc.push_back(h);
    if (h.a < p.a || h.b < p.b)
      exc.push_back(h);
  }
  if (need >= 0 && search(std::move(inc), need, r, s, true, count, answer))
    return true;
  answer->resize(base);
  if (search(std::move(exc), k, u, v, true, count, answer))
    return true;
  return fail();
}
struct Node {
  vector<I> row;
  int l = -1, r = -1, id = -1;
};
// A node bounds ALL witness locations in its interval. With no assumption on
// chronological monotonicity, maximize the capacity and minimize every loss.
struct Tree {
  vector<Node> a;
  int m;
  Tree(const I *records, int n, int m) : m(m) {
    a.reserve(2 * n);
    auto build = [&](auto &self, int left, int right) -> int {
      int b = a.size();
      a.emplace_back();
      Node &z = a[b];
      if (left == right) {
        z.row.assign(records + (m + 1) * left, records + (m + 1) * (left + 1));
        z.id = left;
      } else {
        int mid = (left + right) / 2;
        z.l = self(self, left, mid);
        z.r = self(self, mid + 1, right);
        auto &u = a[z.l].row, &v = a[z.r].row;
        z.row.resize(m + 1);
        z.row[0] = max(u[0], v[0]);
        for (int i = 1; i <= m; i++)
          z.row[i] = min(u[i], v[i]);
      }
      return b;
    };
    build(build, 0, n - 1);
  }
};
extern "C" int solve(int m, int base, const I *x, int nx, const I *y, int ny,
                     I *ids, I *meta) {
  try {
    Count c;
    Tree X(x, nx, m), Y(y, ny, m);
    int best = base, ix = -1, iy = -1;
    vector<int> sol;
    auto rec = [&](auto &self, int a, int b, int n, int h) -> void {
      if (best == m)
        return;
      const Node &u = X.a[a];
      const Node &v = Y.a[b];
      bool leaf = n == 1 && h == 1;
      ++c.rect;
      if (leaf)
        ++c.leaf;
      vector<Cell> t(m);
      for (int i = 0; i < m; i++)
        t[i] = {u.row[i + 1], v.row[i + 1], 0, i};
      vector<int> answer;
      if (!search(t, best + 1, u.row[0], v.row[0], leaf, c,
                  leaf ? &answer : nullptr))
        return;
      if (leaf) {
        ++best;
        ix = u.id;
        iy = v.id;
        sol = answer;
        int hi = m;
        while (best < hi) {
          int q = (best + hi + 1) / 2;
          answer.clear();
          if (search(t, q, u.row[0], v.row[0], true, c, &answer)) {
            best = q;
            sol = answer;
          } else
            hi = q - 1;
        }
        return;
      }
      if (n >= h) {
        self(self, u.l, b, (n + 1) / 2, h);
        self(self, u.r, b, n / 2, h);
      } else {
        self(self, a, v.l, n, (h + 1) / 2);
        self(self, a, v.r, n, h / 2);
      }
    };
    rec(rec, 0, 0, nx, ny);
    if (ix >= 0 && int(sol.size()) != best)
      throw 2;
    for (size_t k = 0; k < sol.size(); k++)
      ids[k] = sol[k];
    meta[0] = ix;
    meta[1] = iy;
    meta[2] = c.rect;
    meta[3] = c.leaf;
    meta[4] = c.branch;
    return best;
  } catch (...) {
    return -1;
  }
}
