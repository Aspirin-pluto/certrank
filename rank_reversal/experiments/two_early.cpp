// PAR-2 with one checkpoint. All values are totals in integer clock ticks.
// Intersect no LP, path or exact solution here: these are raw-log bounds.
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <numeric>
#include <vector>
using namespace std;
using Tick = int64_t;

struct Site {
    Tick t, cut, lead;
    int side, rank[2];
};

// The sum of the i+j selected first losses comes from one or two sorted
// arrays. Reusing a run is forbidden even if several times are tied.
static Tick best_sum(const vector<Tick>& a, const vector<Tick>& b, int i, int j,
                     Tick f, Tick g) {
    assert(1 <= i+j && i+j <= 2);
    const auto& x = i ? a : b;
    const auto& y = j ? b : a;
    auto score = [&](Tick s) { return min(f-s, g+s); };
    Tick best = INT64_MIN;
    if (i+j == 1) {
        for (Tick value : x) best=max(best,score(value));
    } else {
        int l=0, r=int(y.size())-1;
        while (l<int(x.size()) && r>=0 && ((i && j) || l<r)) {
            Tick s=x[l]+y[r];
            best=max(best,score(s));
            if (2*s <= f-g) ++l; else --r;
        }
    }
    return best;
}

// Output columns: count, two early solves, exceptional count, no exchange.
// Feed ordered sites (t, left, absolute lead, winner) above the public floor.
// The event at H, if eligible, has cut H; the left limit there has cut H-1.
extern "C" void two_early(int m, const Tick* vals, int ns, const Tick* sites,
                           Tick ell, Tick H, Tick floor, Tick* out) {
    vector<Tick> col[2];
    for (int r=0;r<m;r++) col[vals[2*r+1]].push_back(vals[2*r]);
    for (auto& x:col) sort(x.begin(),x.end());
    vector<Site> z(ns);
    for (int r=0;r<ns;r++) {
        auto t=sites+4*r;
        auto& w=z[r];
        w={t[0],t[0]-t[1],t[2],int(t[3]),{0,0}};
        assert(w.cut>=ell && w.lead>floor);
        for(int s:{0,1})
            w.rank[s]=upper_bound(col[s].begin(),col[s].end(),w.cut)-col[s].begin();
    }
    fill(out,out+4*(m+1),floor);
    vector<Tick> A,B,pa(m+1),pb(m+1),xe(m+1),xr(m+1),yr(m+1);
    for (int ip=0;ip<ns;ip++) {
        const auto& p=z[ip];
        int s=p.side, na=p.rank[s], nb=p.rank[1-s];
        const auto& a=col[s]; const auto& b=col[1-s];
        int la=int(a.size())-na, lb=int(b.size())-nb;
        Tick dp=2*p.t-ell;
        A.clear(); B.clear();
        for (int k=na-1;k>=0;k--) A.push_back(2*p.t-a[k]);
        for (int k=0;k<nb;k++) B.push_back(b[k]-ell);
        int emax=0,rmax=0;
        for (int e=1;e<=na+lb;e++) {
            xe[e]=xe[e-1]+(e<=na ? A[e-1] : dp);
            if (p.lead-xe[e]<=floor) break;
            emax=e;
        }
        for (int r=1;r<=la+nb;r++) {
            xr[r]=xr[r-1]+(r<=la ? 0 : B[r-la-1]);
            if (p.lead-xr[r]<=floor) break;
            rmax=r;
        }
        for (int iq=ip+1;iq<ns;iq++) {
            const auto& q=z[iq];
            if (p.side==q.side) continue;
            Tick dq=(q.cut==H ? H : 2*q.t)-ell;
            int mid=q.rank[s]-na, tail=int(b.size())-q.rank[1-s];
            int d=q.cut==H ? max(0,int(upper_bound(a.begin(),a.end(),H-p.t+ell)-a.begin())-na) : mid;
            assert(0<=d && d<=mid);
            for(int k=1;k<=min(la,rmax);k++)
                pa[k]=pa[k-1]+(k<=mid ? a[na+k-1]-ell : dq);
            for(int k=1;k<=min(lb,emax);k++)
                pb[k]=pb[k-1]+(k<=tail ? 0 : dq+ell-b[b.size()-k]);
            int top=0,u=0,v=0;
            for(int r=1;r<=rmax;r++) {
                Tick ya=u==la ? INT64_MAX : pa[u+1]-pa[u];
                Tick yb=v==nb ? INT64_MAX : dq-B[nb-v-1];
                yr[r]=yr[r-1]+min(ya,yb);
                if(q.lead-yr[r]<=floor) break;
                if(ya<=yb) ++u; else ++v;
                top=r;
            }
            for(int e=0;e<=emax;e++) {
                Tick sum=p.lead+q.lead-e*dp;
                if(sum<2*(floor+1)) break;
                for(int r=0;r<=top;r++) {
                    Tick cap=min({p.lead-xe[e]-xr[r],q.lead-yr[r],(sum-yr[r])/2});
                    if(cap<=floor) break;
                    auto row=out+4*(e+r);
                    row[0]=max(row[0],cap);
                    if(max(e,e+r-d)>2) row[2]=max(row[2],cap);
                    if(min(na,e)+min(nb,r)>2) row[3]=max(row[3],cap);
                }
            }
            // For each fixed i,j,h keep only the strictly rising part of g.
            // At most two values of beta have an interior balance on it.
            for(int i=0;i<=min({2,na,emax});i++)
            for(int j=0;j<=min({2-i,nb,top});j++) {
                Tick M=accumulate(A.begin(),A.begin()+i,Tick(0))
                      +accumulate(B.begin(),B.begin()+j,Tick(0));
                Tick N=accumulate(A.end()-i,A.end(),Tick(0))
                      +accumulate(B.end()-j,B.end(),Tick(0));
                const int amax=min(la,top-j), bmax=min(lb,emax-i);
                if(p.lead-M<=floor || q.lead-i*dp-j*dq+N<=floor) continue;
                for(int t=0;t<=amax+bmax;t++) {
                    auto& best=out[4*(t+i+j)+1];
                    Tick prev=INT64_MIN;
                    int interiors=0;
                    for(int beta=max(0,t-amax);beta<=min(t,bmax);beta++) {
                        Tick f=p.lead-beta*dp;
                        if(f-M<=best) break;
                        Tick g=q.lead-i*dp-j*dq-pa[t-beta]-pb[beta];
                        if(g<=prev) break;
                        prev=g;
                        if(g+N<=best) continue;
                        if(f-g<=2*M) best=max(best,f-M);
                        else if(f-g>=2*N) best=max(best,g+N);
                        else {
                            ++interiors;
                            assert(interiors<=2);
                            best=max(best,best_sum(A,B,i,j,f,g));
                        }
                    }
                }
            }
        }
    }
}
