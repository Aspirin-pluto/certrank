// Independent direct evaluation of the two-class hidden-count upper bound.
// Input sites sorted by chronological order (left limit first on ties).
// Only integer arithmetic; all paper sums fit in signed 64-bit integers.
#include <algorithm>
#include <array>
#include <cstdint>
#include <numeric>
#include <vector>
using std::vector;
using I=std::int64_t;
struct Site {
    I t, before, allowance, winner;
    int max_hide;
    vector<I> loss;
    vector<int> order;
};

extern "C" int audit(int n, const I* records, int k, const I* events,
                     I low, I H, int limit, I* out) {
    vector<Site> sites;
    for(int i=0;i<k;++i) {
        const I* s=events+4*i;
        Site z{s[0],s[1],s[2],s[3],0,{},{}};
        if (z.t-z.before<low) return -1;
        auto cost=[&](I t){return t<=z.t-z.before?t:2*z.t;};
        for(int j=0;j<n;++j) {
            I t=records[2*j];
            bool winner=records[2*j+1]==z.winner;
            z.loss.push_back(winner?cost(H)-cost(t):cost(t)-cost(low));
        }
        z.order.resize(n);
        std::iota(z.order.begin(),z.order.end(),0);
        std::sort(z.order.begin(),z.order.end(),[&](int x,int y){return z.loss[x]<z.loss[y];});
        I remaining=z.allowance;
        for(int j:z.order) {
            remaining-=z.loss[j];
            if(remaining<0) break;
            ++z.max_hide;
        }
        sites.push_back(std::move(z));
    }
    int best=0;
    vector<std::array<int,3>> hits;
    vector<I> yr(n+1,0);
    for(int i=0;i<k;++i) {
        const Site& p=sites[i];
        if(p.max_hide<best) continue;
        vector<char> E(n);
        vector<I> xe{0},xr{0};
        for(int a:p.order) {
            E[a]=((records[2*a+1]==p.winner)==(records[2*a]<=p.t-p.before));
            auto &z=E[a]?xe:xr;
            if(z.back()+p.loss[a]<=p.allowance) z.push_back(z.back()+p.loss[a]);
        }
        for(int j=i+1;j<k;++j) {
            const Site& q=sites[j];
            if(p.winner==q.winner) continue;
            // q.max_hide is a bound on true solutions, not necessarily on
            // the two-class relaxation. Never prune by that quantity.
            int r=0;
            for(int a:q.order) if(!E[a]) {
                if(r+1>=int(xr.size())) break;
                I cost=yr[r]+q.loss[a];
                if(cost>q.allowance) break;
                yr[++r]=cost;
            }
            if(r+int(xe.size())-1<best) continue;
            for(int e=0;e<int(xe.size());++e) {
                I charge=std::max<I>(0,e*(2*p.t-low)-p.allowance);
                // Both remaining allowances decrease as e increases.
                while(r>=0 && (xe[e]+xr[r]>p.allowance || yr[r]+charge>q.allowance)) --r;
                if(r<0) break;
                if(r+e>best){best=r+e;hits.clear();}
                if(r+e==best)hits.push_back({i,j,e});
            }
        }
    }
    out[0]=best;
    for(int r=0;r<int(hits.size()) && r<limit;++r)
        for(int t=0;t<3;++t) out[1+3*r+t]=hits[r][t];
    return int(hits.size());
}
