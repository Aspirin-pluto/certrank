// Exact nearest fixed-cardinality sums for one or two sorted lists.
// All arithmetic is in signed 64-bit microseconds on the released data.
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <vector>
#include <numeric>
using Tick = int64_t;

struct Group {
    const Tick *v;
    int n, k;
    std::vector<Tick> prefix, step;
    Tick later = 0; // largest possible offset from all following groups
    Group(const Tick *v, int n, int k): v(v), n(n), k(k), prefix(n+1), step(n+1) {
        for (int i=0; i<n; ++i) {
            assert(!i || v[i-1]<=v[i]);
            prefix[i+1] = prefix[i]+v[i];
            step[i+1] = std::gcd(step[i],v[i]-v[0]);
        }
    }
    Tick span(int end, int need) const {
        return prefix[end]-prefix[end-need]-prefix[need];
    }
};

struct Search {
    Tick f, g, cap, best;
    int64_t work = 0;
    void visit(const Group *a, int end, int need, Tick x) {
        // x is the offset from choosing the cheapest entries at each
        // remaining quota. All attainable offsets in this subtree lie
        // in [x, x + span + later]. Both endpoints are attainable.
        ++work;
        Tick hi = x + a->span(end,need) + a->later;
        if (g+hi<=best || f-x<=best) return;
        best = std::max({best, std::min(f-x,g+x), std::min(f-hi,g+hi)});
        if (best==cap || f-x<=best || g+hi<=best) return;

        // A shorter prefix may have a coarser grid than the full list.
        // An improvement needs x + d*t strictly between best-g and f-best.
        if (!a->later) {
            Tick d = a->step[end];
            assert(d>0 && best>=g+x);
            if (x+((best-g-x)/d+1)*d >= f-best) return;
        }
        if (!a->later && need==2) {
            // Walk the sorted pair-sum matrix toward the ideal crossing.
            int i=0, j=end-1;
            while (i<j) {
                Tick z = x+a->v[i]+a->v[j]-a->prefix[2];
                best = std::max(best,std::min(f-z,g+z));
                if (best==cap) return;
                if (g+z < f-z) ++i;
                else --j;
            }
            return;
        }
        // Condition on the largest selected index and recurse only on
        // smaller indices. Duplicates retain their distinct positions.
        for (int t=need-1; t<end; ++t) {
            Tick y = x+a->v[t]-a->v[need-1];
            if (f-y<=best) break;
            if (need>1) visit(a,t,need-1,y);
            else if (a->later) visit(a+1,a[1].n,a[1].k,y);
            else best = std::max(best,std::min(f-y,g+y));
            if (best==cap) return;
        }
    }
};

extern "C" Tick bounded_sums(const Tick *v, int n, int k, int m, int j,
                             Tick f, Tick g, Tick cap, Tick best, Tick *work) {
    Group a[] = {Group(v,n,k), Group(v+n,m,j)};
    a[0].later = a[1].span(m,j);
    Search search{f,g,cap,best};
    search.visit(a,n,k,0);
    *work = search.work;
    return search.best;
}
