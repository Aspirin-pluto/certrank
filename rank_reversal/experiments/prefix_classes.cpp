// Independent ordered-prefix cost checker for the common PAR-2 release.
// For each first site use a sorted first-gain prefix, allowing boundary ties.
// Each second site is handled in O(log n) after O(n log n) per first site.
#include <algorithm>
#include <array>
#include <cstdint>
#include <numeric>
#include <vector>

using I = std::int64_t;
using std::vector;

// Each list is in increasing runtime order. Store two disjoint groups:
// records strictly below the first cutoff, and ones tied there.
struct List {
    vector<I> times, optional{0}, ties{0};
    vector<int> through{0};

    void add(I t, bool tie) {
        times.push_back(t);
        optional.push_back(optional.back() + (tie ? 0 : t));
        if (tie) ties.push_back(ties.back() + t);
        through.push_back(int(ties.size())-1);
    }

    int split(I at) const {
        return std::upper_bound(times.begin(),times.end(),at)-times.begin();
    }

    // Scan an ascending second-loss class. Its loss is a + b*t.
    // The globally cheapest hidden records may include at most quota ties.
    // Every prefix can be evaluated in constant time: all its optional
    // records plus the earliest still eligible ties in the scan direction.
    bool take(int lo, int hi, I a, I b, int& quota, I& slack, int& hid) const {
        auto test = [&](int length, bool commit) {
            int l = b<0 ? hi-length : lo;
            int r = b<0 ? hi : lo+length;
            int x=through[l], y=through[r];
            int count = r-l-(y-x);
            I sum = optional[r]-optional[l];
            if (b<0) x=std::max(x,y-quota);
            else y=std::min(y,x+quota);
            count+=y-x;
            sum+=ties[y]-ties[x];
            I loss=a*count+b*sum;
            if (loss>=slack) return false;
            if (commit) {
                slack-=loss;
                quota-=y-x;
                hid+=count;
            }
            return true;
        };
        if (test(hi-lo,true)) return true;
        int L=0,R=hi-lo;
        while (L+1<R) {
            int mid=(L+R)/2;
            if (test(mid,false)) L=mid;
            else R=mid;
        }
        test(L,true);
        return false;
    }
};

static I loss(I h, I at, I t, bool winner, I low, I H) {
    I actual = t<=at ? t : 2*h;
    return winner ? (H<=at ? H : 2*h)-actual : actual-low;
}

extern "C" int ordered_cost(int m, const I* rec, I low, I H, int first,
                            int p, const I* x, int q, const I* y, I* ans) {
    // Arrays x,y store triples (h, h-left, real lead minus n*epsilon).
    // The caller guarantees any eligible site is at or above low.
    if (!p || !q || !m) return -1;
    vector<int> order(m);
    std::iota(order.begin(),order.end(),0);
    vector<I> X(m);
    int best=m+1, cheapest=m+1, min_k=m+1;
    for (int i=0; i<p; ++i) {
        for (int t=0; t<m; ++t)
            X[t]=loss(x[3*i],x[3*i+1],rec[2*t],rec[2*t+1]==first,low,H);
        std::sort(order.begin(),order.end(),[&](int a,int b){return X[a]<X[b];});
        I cap=x[3*i+2];
        int hidden=0;
        while (hidden<m && X[order[hidden]]<cap)
            cap-=X[order[hidden++]];
        if (hidden==m) return -2;
        int k=m-hidden;
        if (k<min_k) {
            min_k=k;
            cheapest=m+1;
        }
        if (k>=best && (k!=min_k || k>=cheapest)) continue;
        I cutoff=X[order[hidden]];
        int left=hidden;
        std::array<List,2> tab;
        for (int t=0;t<m;++t) if (X[t]<=cutoff) {
            bool tie=X[t]==cutoff;
            tab[rec[2*t+1]].add(rec[2*t],tie);
            if (!tie) --left;
        }
        if (left<0) return -3;
        const auto& W=tab[1-first];
        const auto& L=tab[first];
        int nh=0;
        for (int j=0;j<q;++j) {
            I h=y[3*j],at=y[3*j+1],slack=y[3*j+2];
            int quota=left, hid=0;
            if (at==H) {
                // At the horizon the winner costs H-t and the loser t-low.
                // This single exceptional ordering may be sorted directly.
                vector<std::pair<I,bool>> cost;
                for (int t=0;t<m;++t) if (X[t]<=cutoff)
                    cost.emplace_back(loss(h,at,rec[2*t],rec[2*t+1]!=first,low,H),
                                      X[t]==cutoff);
                std::sort(cost.begin(),cost.end());
                for (auto [v,tie]:cost) {
                    if (tie && !quota) continue;
                    if (v>=slack) break;
                    if (tie) --quota;
                    slack-=v;
                    ++hid;
                }
            } else {
                int w=W.split(at), l=L.split(at);
                // Increasing losses: unfinished winner, solved loser,
                // solved winner, unfinished loser.
                if (W.take(w,W.times.size(),0,0,quota,slack,hid) &&
                    L.take(0,l,-low,1,quota,slack,hid) &&
                    W.take(0,w,2*h,-1,quota,slack,hid))
                    L.take(l,L.times.size(),2*h-low,0,quota,slack,hid);
            }
            nh=std::max(nh,hid);
            if (nh==hidden) break;
        }
        if (nh>hidden) return -4;
        best=std::min(best,m-nh);
        if (k==min_k) cheapest=std::min(cheapest,m-nh);
    }
    ans[0]=min_k;
    ans[1]=cheapest;
    ans[2]=best;
    return 0;
}
